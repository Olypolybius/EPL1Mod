// Package patch holds the changes to the firmware, as data. See docs/how-it-works.md for the format.
package patch

import "embed"

//go:embed *.json pages/*.jpg
var FS embed.FS
