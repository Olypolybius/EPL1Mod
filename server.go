package main

import (
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"time"

	"epl1mod/internal/card"
	"epl1mod/internal/firmware"
)

//go:embed page.html
var page string

type state struct {
	Step    string `json:"step"` // "", download, patch, write, done, error
	Percent int    `json:"percent"`
	Text    string `json:"text"`
}

type app struct {
	token  string
	host   string
	drives func() []card.Drive
	mu     sync.Mutex
	state  state
	seen   time.Time
	stock  []byte // original firmware chosen by hand
	quit   chan struct{}
}

func (a *app) set(s state) { a.mu.Lock(); a.state = s; a.mu.Unlock() }

func (a *app) busy() bool {
	return a.state.Step == "download" || a.state.Step == "patch" || a.state.Step == "write"
}

type drive struct {
	card.Drive
	Problem string `json:"problem"`
}

func (a *app) list() []drive {
	l := []drive{}
	for _, d := range a.drives() {
		l = append(l, drive{d, d.Problem(firmware.StockSize)})
	}
	return l
}

func (a *app) install(root, choice string) (string, error) {
	a.mu.Lock()
	stock := a.stock
	a.mu.Unlock()
	if stock == nil {
		var err error
		if stock, err = firmware.Stock(func(done, total int64) {
			s := state{Step: "download"}
			if total > 0 {
				s.Percent = int(done * 100 / total)
			}
			a.set(s)
		}); err != nil {
			return "", err
		}
	}
	a.set(state{Step: "patch"})
	b, err := build(stock, choice)
	if err != nil {
		return "", err
	}
	a.set(state{Step: "write"})
	return card.Write(root, b)
}

func answer(w http.ResponseWriter, v any, err error) {
	w.Header().Set("Content-Type", "application/json")
	if err != nil {
		w.WriteHeader(http.StatusBadRequest)
		v = map[string]string{"error": err.Error()}
	}
	json.NewEncoder(w).Encode(v)
}

func (a *app) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	// Only this computer, and only the page we opened: other web pages know neither the host and port nor the token.
	w.Header().Set("Cache-Control", "no-store")
	if r.Host != a.host {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	if r.Method == "GET" && r.URL.Path == "/" {
		if subtle.ConstantTimeCompare([]byte(r.URL.Query().Get("key")), []byte(a.token)) != 1 {
			http.Error(w, "Start EPL1Mod again to open this page.", http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
		w.Header().Set("Referrer-Policy", "no-referrer")
		io.WriteString(w, strings.NewReplacer("{{TOKEN}}", a.token, "{{VERSION}}", version).Replace(page))
		return
	}
	if subtle.ConstantTimeCompare([]byte(r.Header.Get("X-Key")), []byte(a.token)) != 1 {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	a.mu.Lock()
	a.seen = time.Now()
	a.mu.Unlock()
	switch r.Method + " " + r.URL.Path {
	case "GET /cards":
		answer(w, a.list(), nil)
	case "GET /state":
		a.mu.Lock()
		s := a.state
		a.mu.Unlock()
		answer(w, s, nil)
	case "POST /original":
		b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, firmware.StockSize+1))
		if err == nil {
			err = firmware.CheckStock(b)
		} else {
			err = errors.New("this is not the original E-PL1 firmware 1.3: the file is too large")
		}
		if err == nil {
			a.mu.Lock()
			a.stock = b
			a.mu.Unlock()
			firmware.Keep(b)
		}
		answer(w, "ok", err)
	case "POST /install":
		var q struct{ Card, Firmware string }
		if err := json.NewDecoder(io.LimitReader(r.Body, 4096)).Decode(&q); err != nil {
			answer(w, nil, err)
			return
		}
		ok := false
		for _, d := range a.list() { // never write to anything but a removable drive that was listed
			ok = ok || d.Path == q.Card && d.Problem == ""
		}
		if _, known := choices[q.Firmware]; !ok || !known {
			answer(w, nil, errors.New("this SD card is no longer there. Insert it again and select it"))
			return
		}
		a.mu.Lock()
		if a.busy() {
			a.mu.Unlock()
			answer(w, nil, errors.New("the installer is already working"))
			return
		}
		a.state = state{Step: "download"}
		a.mu.Unlock()
		go func() {
			p, err := a.install(q.Card, q.Firmware)
			if err != nil {
				a.set(state{Step: "error", Text: err.Error()})
				return
			}
			a.set(state{Step: "done", Percent: 100, Text: p})
		}()
		answer(w, "ok", nil)
	default:
		http.NotFound(w, r)
	}
}

// The program ends by itself once its page has been closed for a while, but never while it works.
func (a *app) watch() {
	for range time.Tick(5 * time.Second) {
		a.mu.Lock()
		end := !a.busy() && time.Since(a.seen) > 3*time.Minute
		a.mu.Unlock()
		if end {
			close(a.quit)
			return
		}
	}
}

func newApp(host string) *app {
	k := [16]byte{}
	rand.Read(k[:])
	return &app{token: hex.EncodeToString(k[:]), host: host, drives: card.Drives, seen: time.Now(), quit: make(chan struct{})}
}

func serve(browser bool) error {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return err
	}
	a := newApp(l.Addr().String())
	url := fmt.Sprintf("http://%s/?key=%s", a.host, a.token)
	fmt.Println("EPL1Mod", version, "is open in your web browser:", url)
	go a.watch()
	go http.Serve(l, a)
	if browser {
		if err := openBrowser(url); err != nil {
			return fmt.Errorf("the web browser could not be opened: %w", err)
		}
	}
	<-a.quit
	return nil
}
