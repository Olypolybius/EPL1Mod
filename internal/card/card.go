// Package card finds SD cards and writes the update file on one.
package card

import (
	"bytes"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

const (
	Folder = "DCOLYMP"
	File   = "E0749999.BIN" // the name the camera looks for: E, model 074, 9999
)

// Drive is a removable drive.
type Drive struct {
	Path   string `json:"path"`
	Label  string `json:"label"`
	System string `json:"system"` // FAT32, exFAT ...
	Size   uint64 `json:"size"`
	Free   uint64 `json:"free"`
}

// Problem says why the camera could not use this card, or "".
func (d Drive) Problem(need uint64) string {
	if s := strings.ToUpper(d.System); s != "" && !strings.HasPrefix(s, "FAT") {
		return "The camera cannot read this card (" + d.System + "). Use a card of 32 GB or less and format it in the camera."
	}
	if d.Free < need {
		return "There is not enough free space on this card. Format it in the camera."
	}
	return ""
}

// Write puts the update file into <root>/DCOLYMP and reads it back. The folder may hold nothing else, because the camera's updater
// expects a single file there. Nothing else on the card is touched.
func Write(root string, data []byte) (string, error) {
	dir := filepath.Join(root, Folder)
	if entries, err := os.ReadDir(dir); err == nil {
		for _, e := range entries {
			if !strings.EqualFold(e.Name(), File) {
				return "", fmt.Errorf("the folder %s already holds another file (%s). Copy your photos off the card and format it in the camera, then try again", dir, e.Name())
			}
		}
	} else if !errors.Is(err, os.ErrNotExist) {
		return "", err
	}
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return "", fmt.Errorf("the card could not be written (is its lock switch on?): %w", err)
	}
	p := filepath.Join(dir, File)
	if err := writeAndCheck(p, data); err != nil {
		os.Remove(p) // never leave an incomplete update file on the card
		return "", fmt.Errorf("writing failed, and the update file was removed again: %w", err)
	}
	return p, nil
}

func writeAndCheck(p string, data []byte) error {
	f, err := os.Create(p)
	if err != nil {
		return err
	}
	_, err = f.Write(data)
	if e := f.Sync(); err == nil {
		err = e
	}
	if e := f.Close(); err == nil {
		err = e
	}
	if err != nil {
		return err
	}
	back, err := os.ReadFile(p)
	if err != nil {
		return err
	}
	if !bytes.Equal(back, data) {
		return errors.New("the file on the card differs from what was written, so the card may be faulty")
	}
	return nil
}
