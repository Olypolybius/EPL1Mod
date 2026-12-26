package card

import (
	"os"
	"path/filepath"
	"testing"
)

func TestWrite(t *testing.T) {
	root := t.TempDir()
	for _, data := range []string{"first", "second"} { // the second run replaces our own file
		p, err := Write(root, []byte(data))
		if err != nil {
			t.Fatal(err)
		}
		if b, _ := os.ReadFile(p); string(b) != data {
			t.Fatal("wrong content")
		}
	}
}

func TestLeavesOtherFilesAlone(t *testing.T) {
	root := t.TempDir()
	os.Mkdir(filepath.Join(root, Folder), 0o755)
	other := filepath.Join(root, Folder, "OTHER.BIN")
	os.WriteFile(other, []byte("x"), 0o644)
	if _, err := Write(root, []byte("data")); err == nil {
		t.Fatal("wrote next to another file")
	}
	if b, _ := os.ReadFile(other); string(b) != "x" {
		t.Fatal("changed another file")
	}
	if _, err := os.Stat(filepath.Join(root, Folder, File)); err == nil {
		t.Fatal("left an update file behind")
	}
}

func TestProblem(t *testing.T) {
	for _, c := range []struct {
		d  Drive
		ok bool
	}{{Drive{System: "FAT32", Free: 100}, true}, {Drive{System: "FAT", Free: 100}, true}, {Drive{System: "exFAT", Free: 100}, false}, {Drive{System: "NTFS", Free: 100}, false}, {Drive{System: "FAT32", Free: 10}, false}} {
		if (c.d.Problem(50) == "") != c.ok {
			t.Error(c.d)
		}
	}
}

func TestDrives(t *testing.T) { t.Log(Drives()) } // must not crash
