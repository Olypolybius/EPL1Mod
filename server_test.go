package main

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"epl1mod/internal/card"
	"epl1mod/internal/firmware"
)

func testApp(t *testing.T) (*app, *httptest.Server, string) {
	root := t.TempDir()
	a := newApp("")
	a.drives = func() []card.Drive {
		return []card.Drive{{Path: root, System: "FAT32", Size: 8e9, Free: 8e9}, {Path: "X:\\", System: "exFAT", Size: 64e9, Free: 64e9}}
	}
	s := httptest.NewServer(a)
	t.Cleanup(s.Close)
	a.host = strings.TrimPrefix(s.URL, "http://")
	return a, s, root
}

func call(t *testing.T, s *httptest.Server, method, path, body, key string) (int, string) {
	r, _ := http.NewRequest(method, s.URL+path, strings.NewReader(body))
	r.Header.Set("X-Key", key)
	res, err := http.DefaultClient.Do(r)
	if err != nil {
		t.Fatal(err)
	}
	b, _ := io.ReadAll(res.Body)
	return res.StatusCode, string(b)
}

func TestOnlyOurPageMayAsk(t *testing.T) {
	a, s, _ := testApp(t)
	for _, p := range []string{"/", "/?key=wrong", "/cards", "/state"} {
		if c, _ := call(t, s, "GET", p, "", "wrong"); c != 403 {
			t.Error(p, c)
		}
	}
	if c, b := call(t, s, "GET", "/?key="+a.token, "", ""); c != 200 || !strings.Contains(b, a.token) {
		t.Error("page", c)
	}
	r, _ := http.NewRequest("GET", s.URL+"/?key="+a.token, nil)
	r.Host = "evil.example"
	if res, err := http.DefaultClient.Do(r); err != nil || res.StatusCode != 403 {
		t.Error("other host name accepted")
	}
}

func TestWritesOnlyToListedCards(t *testing.T) {
	a, s, _ := testApp(t)
	for _, c := range []string{`C:\`, `X:\`, ""} {
		b, _ := json.Marshal(map[string]string{"card": c, "firmware": "3.8"})
		if code, _ := call(t, s, "POST", "/install", string(b), a.token); code != 400 {
			t.Error("accepted", c)
		}
	}
	if code, _ := call(t, s, "POST", "/original", "not firmware", a.token); code != 400 {
		t.Error("accepted a wrong firmware file")
	}
}

func TestInstall(t *testing.T) {
	p := os.Getenv("EPL1_STOCK")
	if p == "" {
		t.Skip("EPL1_STOCK is not set")
	}
	a, s, root := testApp(t)
	a.stock, _ = os.ReadFile(p)
	for fw, sum := range map[string]string{"3.8": "ff19b6eccfe1", "4.8": "bb752285925e", "original": firmware.StockSHA256[:12]} {
		b, _ := json.Marshal(map[string]string{"card": root, "firmware": fw})
		if code, m := call(t, s, "POST", "/install", string(b), a.token); code != 200 {
			t.Fatal(m)
		}
		var st state
		for i := 0; i < 300 && st.Step != "done" && st.Step != "error"; i++ {
			time.Sleep(50 * time.Millisecond)
			_, m := call(t, s, "GET", "/state", "", a.token)
			json.Unmarshal([]byte(m), &st)
		}
		out, _ := os.ReadFile(filepath.Join(root, card.Folder, card.File))
		if st.Step != "done" || firmware.Sum(out)[:12] != sum {
			t.Error(fw, st)
		}
	}
}
