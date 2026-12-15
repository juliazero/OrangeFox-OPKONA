"""Use the existing Health HAL and the tested OnePlus fastboot USB identity.

Only change the dedicated OPKONA recovery init configuration. The AOSP
ConfigFS action must own the PID and UDC binding; a second device action
would attempt to change the PID after the gadget was already bound.
"""
from pathlib import Path
import sys
def stage(root):
    root=Path(root)
    p=root/"bootable/recovery/etc/init.rc"
    s=p.read_text()
    def replace(old,new):
        nonlocal s
        if new in s:return
        assert s.count(old)==1,old
        s=s.replace(old,new,1)
    replace("on property:sys.usb.config=fastboot\n    start fastbootd\n",
            "on property:sys.usb.config=fastboot\n    start health-hal-2-1\n    start fastbootd\n")
    replace("on property:sys.usb.config=fastboot && property:sys.usb.ffs.ready=1 && property:sys.usb.configfs=1\n    write /config/usb_gadget/g1/idProduct 0x4EE0\n",
            "on property:sys.usb.config=fastboot && property:sys.usb.ffs.ready=1 && property:sys.usb.configfs=1\n    write /config/usb_gadget/g1/idVendor 0x18D1\n    write /config/usb_gadget/g1/idProduct 0xD00D\n")
    # MTP may previously have selected the OnePlus VID.
    for mode in ("adb","sideload"):
        anchor=f"on property:sys.usb.config={mode} && property:sys.usb.ffs.ready=1 && property:sys.usb.configfs=1\n"
        replace(anchor+"    write /config/usb_gadget/g1/idProduct 0xD001\n",
                anchor+"    write /config/usb_gadget/g1/idVendor 0x18D1\n    write /config/usb_gadget/g1/idProduct 0xD001\n")
    p.write_text(s)
if __name__=="__main__":
    stage(sys.argv[1])
    print("OPKONA_FASTBOOTD_INIT_PASS")
