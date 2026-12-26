package firmware

import (
	"os"
	"testing"
	"testing/fstest"

	"epl1mod/patch"
)

// Set EPL1_STOCK to the original firmware file to run the tests that need it.
func stock(t *testing.T) []byte {
	p := os.Getenv("EPL1_STOCK")
	if p == "" {
		t.Skip("EPL1_STOCK is not set")
	}
	b, err := os.ReadFile(p)
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func TestBuildsTheTestedFirmware(t *testing.T) {
	s := stock(t)
	for name, sum := range map[string]string{
		"epl1mod-3.8.json": "ff19b6eccfe16dadbe9808e150f0cba3409468a30e836d5fa7e2534ccb56cc5d",
		"epl1mod-4.8.json": "bb752285925e3ba58312593a89e21eaf2437da331edfce1522acd61f603b9665",
	} {
		b, err := Apply(s, patch.FS, name)
		if err != nil {
			t.Fatal(name, err)
		}
		if Sum(b) != sum {
			t.Fatal(name, "differs")
		}
	}
	if CheckStock(s) != nil {
		t.Fatal("Apply changed its input")
	}
}

func TestRefusesOtherFirmware(t *testing.T) {
	s := stock(t)
	s[1000000] ^= 1
	if _, err := Apply(s, patch.FS, "epl1mod-3.8.json"); err == nil {
		t.Fatal("accepted a changed firmware file")
	}
	if _, err := Apply(s[:1000], patch.FS, "epl1mod-3.8.json"); err == nil {
		t.Fatal("accepted a cut firmware file")
	}
}

func TestRefusesDamagedPatch(t *testing.T) {
	s := stock(t)
	head := `{"stock_sha256":"` + StockSHA256 + `","sha256":"` + StockSHA256 + `","ops":[`
	for name, ops := range map[string]string{
		"wrong original": `{"block":0,"offset":"0x10","expect":"0102030405","new":"0000000000"}`,
		"outside":        `{"block":0,"offset":"0x7fffffff","expect":"00","new":"00"}`,
		"no expectation": `{"block":0,"offset":"0x10","new":"00"}`,
		"bad block":      `{"block":9,"offset":"0x10","expect":"00","new":"00"}`,
	} {
		if _, err := Apply(s, fstest.MapFS{"p.json": {Data: []byte(head + ops + `]}`)}}, "p.json"); err == nil {
			t.Error("accepted a patch with", name)
		}
	}
	if b, err := Apply(s, fstest.MapFS{"p.json": {Data: []byte(head + `]}`)}}, "p.json"); err != nil || Sum(b) != StockSHA256 {
		t.Error("unpacking and packing does not give the original back:", err)
	}
}

func TestCatalogAnswer(t *testing.T) {
	good := `<?xml version="1.0" encoding="UTF-8"?><a><firmware_info><file_name>` + StockName + `</file_name><url>https://example.com/x</url></firmware_info></a>`
	if u, err := fileURL([]byte(good)); err != nil || u != "https://example.com/x" {
		t.Error(u, err)
	}
	for _, bad := range []string{"", "<a></a>", "<html>busy", `<a><file_name>OTHER.BIN</file_name><url>https://example.com/x</url></a>`} {
		if _, err := fileURL([]byte(bad)); err == nil {
			t.Error("accepted", bad)
		}
	}
}
