// Package firmware reads the Olympus update file, applies a patch to it and proves the result.
//
// File format (worked out by the EPM2Mod and pen-ep-mods projects): blocks of header (32 bytes), scrambled code, trailer
// (32 bytes: the first 28 bytes of the header again and a checksum word), then a tail that is copied as it is.
package firmware

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"strconv"
	"strings"
)

// The original firmware 1.3 of the E-PL1, as Olympus distributes it.
const (
	StockName   = "OLY_E_074_1302_0000_0000.BIN"
	StockSHA256 = "a76e05f50a83f7ac33ca1dfd43b9b2b67d2fa2b2067bb6e1551d7175a9d5e188"
	StockSize   = 35061824
)

// Each group of 16 code bytes is stored in this order, every byte inverted.
var lanes = [16]int{1, 3, 0, 2, 6, 4, 7, 5, 11, 10, 9, 8, 13, 14, 12, 15}

type block struct{ header, code, trailer []byte }

func Sum(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

// CheckStock says whether b is the untouched original firmware.
func CheckStock(b []byte) error {
	if len(b) != StockSize || Sum(b) != StockSHA256 {
		return errors.New("this is not the original E-PL1 firmware 1.3 (its SHA-256 fingerprint is different)")
	}
	return nil
}

func words(sum uint32, parts ...[]byte) uint32 {
	for _, p := range parts {
		for i := 0; i+4 <= len(p); i += 4 {
			sum += binary.LittleEndian.Uint32(p[i:])
		}
	}
	return sum
}

func unpack(d []byte) (blocks []block, tail []byte, err error) {
	for len(d) >= 64 && d[0] == 'O' && d[1] == 'E' {
		n := int(binary.LittleEndian.Uint32(d[12:]))
		if n%16 != 0 || n > len(d)-64 {
			return nil, nil, errors.New("damaged firmware file: bad block length")
		}
		b := block{d[:32], make([]byte, n), d[32+n : 64+n]}
		for g := 0; g < n; g += 16 {
			for o, l := range lanes {
				b.code[g+o] = d[32+g+l] ^ 0xFF
			}
		}
		if words(0, b.header, b.code, b.trailer) != 0 || !bytes.Equal(b.header[:28], b.trailer[:28]) {
			return nil, nil, errors.New("damaged firmware file: bad checksum")
		}
		blocks, d = append(blocks, b), d[64+n:]
	}
	return blocks, d, nil
}

func repack(blocks []block, tail []byte) []byte {
	var out []byte
	for _, b := range blocks {
		at := len(out)
		out = append(out, b.header...)
		out = append(out, make([]byte, len(b.code))...)
		for g := 0; g < len(b.code); g += 16 {
			for o, l := range lanes {
				out[at+32+g+l] = b.code[g+o] ^ 0xFF
			}
		}
		out = append(out, b.trailer[:28]...)
		out = binary.LittleEndian.AppendUint32(out, -words(0, b.header, b.code, b.trailer[:28]))
	}
	return append(out, tail...)
}

type part struct {
	Hex    string `json:"hex"`
	Copy   string `json:"copy"`
	Length int    `json:"length"`
	File   string `json:"file"`
}

type change struct {
	Block        int    `json:"block"`
	Offset       string `json:"offset"`
	Expect       string `json:"expect"`
	ExpectSHA256 string `json:"expect_sha256"`
	New          string `json:"new"`
	Parts        []part `json:"parts"`
	Note         string `json:"note"`
}

type spec struct {
	StockSHA256 string   `json:"stock_sha256"`
	SHA256      string   `json:"sha256"`
	Ops         []change `json:"ops"`
}

func (c change) bytes(files fs.FS, stock []byte) ([]byte, error) {
	if c.New != "" {
		return hex.DecodeString(c.New)
	}
	var out []byte
	for _, p := range c.Parts {
		switch {
		case p.File != "":
			b, err := fs.ReadFile(files, "pages/"+p.File)
			if err != nil {
				return nil, err
			}
			out = append(out, b...)
		case p.Copy != "":
			at, err := strconv.ParseInt(p.Copy, 0, 64)
			if err != nil || at < 0 || p.Length <= 0 || int(at)+p.Length > len(stock) {
				return nil, errors.New("bad copy")
			}
			out = append(out, stock[at:int(at)+p.Length]...)
		default:
			b, err := hex.DecodeString(p.Hex)
			if err != nil {
				return nil, err
			}
			out = append(out, b...)
		}
	}
	return out, nil
}

// Apply builds the modified firmware from the original one. It stops if any original byte is not what the patch expects,
// if two changes overlap, or if the finished file is not exactly the one that was tested.
func Apply(stock []byte, files fs.FS, name string) ([]byte, error) {
	raw, err := fs.ReadFile(files, name)
	if err != nil {
		return nil, err
	}
	var s spec
	if err := json.Unmarshal(raw, &s); err != nil {
		return nil, err
	}
	if len(s.SHA256) != 64 || s.StockSHA256 != StockSHA256 {
		return nil, errors.New("the patch is not for this firmware")
	}
	if err := CheckStock(stock); err != nil {
		return nil, err
	}
	blocks, tail, err := unpack(stock)
	if err != nil {
		return nil, err
	}
	orig, done := make([][]byte, len(blocks)), make([][]bool, len(blocks))
	for i, b := range blocks {
		orig[i], done[i] = bytes.Clone(b.code), make([]bool, len(b.code))
	}
	for i, c := range s.Ops {
		fail := func(why string) error { return fmt.Errorf("change %d (%s): %s", i, c.Note, why) }
		at64, err := strconv.ParseInt(c.Offset, 0, 64)
		if err != nil || c.Block < 0 || c.Block >= len(blocks) {
			return nil, fail("bad address")
		}
		at := int(at64)
		b, err := c.bytes(files, orig[c.Block])
		if err != nil {
			return nil, fail(err.Error())
		}
		code := blocks[c.Block].code
		if len(b) == 0 || at < 0 || at+len(b) > len(code) {
			return nil, fail("outside the block")
		}
		old := orig[c.Block][at : at+len(b)]
		if c.Expect != "" && !strings.EqualFold(c.Expect, hex.EncodeToString(old)) || c.Expect == "" && c.ExpectSHA256 != Sum(old) {
			return nil, fail("the original firmware holds something else there")
		}
		for j := range b {
			if done[c.Block][at+j] {
				return nil, fail("overlaps another change")
			}
			done[c.Block][at+j] = true
		}
		copy(code[at:], b)
	}
	out := repack(blocks, tail)
	if len(out) != len(stock) || Sum(out) != s.SHA256 {
		return nil, errors.New("the finished firmware is not identical to the tested one")
	}
	return out, nil
}
