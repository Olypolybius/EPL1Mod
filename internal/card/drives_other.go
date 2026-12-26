//go:build !windows

package card

// Drives is only written for Windows. Elsewhere, start the program with -out and the folder of the card.
func Drives() []Drive { return []Drive{} }
