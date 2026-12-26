package card

import (
	"syscall"
	"unsafe"
)

var (
	kernel32  = syscall.NewLazyDLL("kernel32.dll")
	getDrives = kernel32.NewProc("GetLogicalDrives")
	driveType = kernel32.NewProc("GetDriveTypeW")
	volume    = kernel32.NewProc("GetVolumeInformationW")
	space     = kernel32.NewProc("GetDiskFreeSpaceExW")
	errorMode = kernel32.NewProc("SetErrorMode")
)

const removable = 2

// Drives lists the removable drives that hold a readable card.
func Drives() []Drive {
	errorMode.Call(1) // no "insert a disk" window for empty card readers
	mask, _, _ := getDrives.Call()
	list := []Drive{}
	for i := 0; i < 26; i++ {
		if mask&(1<<i) == 0 {
			continue
		}
		root := string(rune('A'+i)) + `:\`
		p, _ := syscall.UTF16PtrFromString(root)
		if t, _, _ := driveType.Call(uintptr(unsafe.Pointer(p))); t != removable {
			continue
		}
		var label, system [261]uint16
		if ok, _, _ := volume.Call(uintptr(unsafe.Pointer(p)), uintptr(unsafe.Pointer(&label[0])), 261, 0, 0, 0, uintptr(unsafe.Pointer(&system[0])), 261); ok == 0 {
			continue
		}
		var free, total, all uint64
		if ok, _, _ := space.Call(uintptr(unsafe.Pointer(p)), uintptr(unsafe.Pointer(&free)), uintptr(unsafe.Pointer(&total)), uintptr(unsafe.Pointer(&all))); ok == 0 {
			continue
		}
		list = append(list, Drive{root, syscall.UTF16ToString(label[:]), syscall.UTF16ToString(system[:]), total, free})
	}
	return list
}
