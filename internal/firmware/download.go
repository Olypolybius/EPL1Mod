package firmware

import (
	"bytes"
	"encoding/xml"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/ulikunitz/xz/lzma"
)

// Olympus' own update service. The request holds the camera model and nothing about the person or their camera
// (no serial number, no real network address).
const catalog = "https://fw01.om-digitalsolutions.net/ww_inform/fcache.do"

const request = `<?xml version='1.0' encoding='utf-8'?><firmware_demand><revision>0001</revision>` +
	`<mac_address>00-00-00-00-00-00</mac_address><time>%s</time><language>ENU</language>` +
	`<application>FWUT</application><type>0000</type><version>00005000</version><os>WIN</os>` +
	`<country_code>0001</country_code><hardwares><firmup_mode>0</firmup_mode><hardware_info>` +
	`<hard_code>OLYE074000000000</hard_code><firmware_version>00001000</firmware_version>` +
	`<serial_no>000000000</serial_no></hardware_info></hardwares></firmware_demand>`

const agent = "EPL1Mod"

func cachePath() string {
	d, err := os.UserCacheDir()
	if err != nil {
		d = os.TempDir()
	}
	return filepath.Join(d, "EPL1Mod", StockName)
}

// Keep saves a checked original firmware file, so that the next run does not download it again.
func Keep(b []byte) {
	p := cachePath()
	if os.MkdirAll(filepath.Dir(p), 0o755) == nil {
		os.WriteFile(p, b, 0o644)
	}
}

func fetch(c *http.Client, req *http.Request, limit int64, progress func(done, total int64)) ([]byte, error) {
	req.Header.Set("User-Agent", agent)
	res, err := c.Do(req)
	if err != nil {
		return nil, err
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("the server answered %s", res.Status)
	}
	var out bytes.Buffer
	buf := make([]byte, 128<<10)
	for {
		n, err := res.Body.Read(buf)
		out.Write(buf[:n])
		if int64(out.Len()) > limit {
			return nil, errors.New("the answer is larger than it should be")
		}
		if progress != nil {
			progress(int64(out.Len()), res.ContentLength)
		}
		if err == io.EOF {
			return out.Bytes(), nil
		}
		if err != nil {
			return nil, err
		}
	}
}

func fileURL(answer []byte) (string, error) {
	d := xml.NewDecoder(bytes.NewReader(answer))
	d.CharsetReader = func(_ string, r io.Reader) (io.Reader, error) { return r, nil }
	var name, url, in string
	for {
		t, err := d.Token()
		if err == io.EOF {
			break
		}
		if err != nil {
			return "", errors.New("the answer of Olympus' server could not be read")
		}
		switch t := t.(type) {
		case xml.StartElement:
			in = t.Name.Local
		case xml.EndElement:
			in = ""
		case xml.CharData:
			if in == "file_name" && name == "" {
				name = strings.TrimSpace(string(t))
			}
			if in == "url" && url == "" {
				url = strings.TrimSpace(string(t))
			}
		}
	}
	if name != StockName || url == "" {
		return "", errors.New("Olympus' server no longer offers firmware 1.3 for the E-PL1")
	}
	return url, nil
}

// Stock returns the original firmware: the copy of an earlier run, or a new download from Olympus.
func Stock(progress func(done, total int64)) ([]byte, error) {
	if b, err := os.ReadFile(cachePath()); err == nil && CheckStock(b) == nil {
		return b, nil
	}
	c := &http.Client{Timeout: 15 * time.Minute}
	req, _ := http.NewRequest("POST", catalog, strings.NewReader(fmt.Sprintf(request, time.Now().UTC().Format("20060102150405"))))
	req.Header.Set("Content-Type", "text/xml; Charset=UTF-8")
	answer, err := fetch(c, req, 1<<20, nil)
	if err != nil {
		return nil, fmt.Errorf("Olympus' update server could not be reached: %w", err)
	}
	url, err := fileURL(answer)
	if err != nil {
		return nil, err
	}
	if req, err = http.NewRequest("GET", url, nil); err != nil {
		return nil, err
	}
	b, err := fetch(c, req, 64<<20, progress)
	if err != nil {
		return nil, fmt.Errorf("the download from Olympus failed: %w", err)
	}
	if len(b) > 3 && b[0] == 0x5D && b[1] == 0 && b[2] == 0 { // sent compressed
		r, err := lzma.NewReader(bytes.NewReader(b))
		if err != nil {
			return nil, err
		}
		if b, err = io.ReadAll(io.LimitReader(r, StockSize+1)); err != nil {
			return nil, fmt.Errorf("the downloaded file is damaged: %w", err)
		}
	}
	if err := CheckStock(b); err != nil {
		return nil, fmt.Errorf("the downloaded file was rejected: %w", err)
	}
	Keep(b)
	return b, nil
}
