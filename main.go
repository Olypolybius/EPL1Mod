// EPL1Mod installs modified firmware for the Olympus PEN E-PL1.
// Without options it opens a page in the web browser. With options it works in a terminal: see -h.
package main

import (
	"flag"
	"fmt"
	"os"

	"epl1mod/internal/card"
	"epl1mod/internal/firmware"
	"epl1mod/patch"
)

var version = "dev" // set when a release is built

// What can be installed, and the patch for it. The original firmware needs none.
var choices = map[string]string{"3.8": "epl1mod-3.8.json", "4.8": "epl1mod-4.8.json", "original": ""}

func build(stock []byte, choice string) ([]byte, error) {
	p, ok := choices[choice]
	if !ok {
		return nil, fmt.Errorf("unknown firmware %q", choice)
	}
	if err := firmware.CheckStock(stock); err != nil {
		return nil, err
	}
	if p == "" {
		return stock, nil
	}
	return firmware.Apply(stock, patch.FS, p)
}

func terminal(out, choice, file string) error {
	var stock []byte
	var err error
	if file != "" {
		stock, err = os.ReadFile(file)
	} else {
		fmt.Println("Getting the original firmware 1.3 from Olympus ...")
		stock, err = firmware.Stock(nil)
	}
	if err != nil {
		return err
	}
	fmt.Println("Building", choice, "...")
	b, err := build(stock, choice)
	if err != nil {
		return err
	}
	p, err := card.Write(out, b)
	if err != nil {
		return err
	}
	fmt.Println("Written and checked:", p)
	fmt.Println("Read docs/install.md before you update the camera.")
	return nil
}

func main() {
	out := flag.String("out", "", "folder of the SD `card`: work in the terminal and write there")
	choice := flag.String("firmware", "3.8", "`3.8` (stabilizer off), 4.8 (stabilizer on, not tested on a camera) or original")
	file := flag.String("original", "", "use this original firmware `file` instead of downloading it")
	browser := flag.Bool("browser", true, "open the web browser")
	flag.Parse()
	var err error
	if *out != "" {
		err = terminal(*out, *choice, *file)
	} else {
		err = serve(*browser)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "Error:", err)
		showError(err.Error())
		os.Exit(1)
	}
}
