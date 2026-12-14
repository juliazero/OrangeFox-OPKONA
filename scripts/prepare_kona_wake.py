"""Restore Oplus touch wake after a successful recovery DRM unblank."""
from pathlib import Path
import sys

def stage(root):
    p=Path(root)/"bootable/recovery/gui/blanktimer.cpp"
    source=p.read_text()
    old='#include <unistd.h>'
    includes='#include <unistd.h>\n#include <fcntl.h>\n#include <errno.h>'
    anchor='\t\t\tgr_fb_blank(false);\n'
    replacement=r"""			gr_fb_blank(false);
			// Kona's panel can be enabled without delivering the touch
			// unblank notification normally provided by the vendor UI.
			// Notify only after the DRM connector is actually enabled.
			{
				std::string enabled;
				const char* notify = "/sys/kernel/oplus_display/notify_panel_blank";
				if (access(notify, W_OK) == 0 &&
				    TWFunc::read_file("/sys/class/drm/card0-DSI-1/enabled", enabled) == 0 &&
				    enabled == "enabled") {
					int fd = open(notify, O_WRONLY | O_CLOEXEC);
					if (fd >= 0) {
						ssize_t ret;
						do {
							ret = write(fd, "1\n", 2);
						} while (ret < 0 && errno == EINTR);
						close(fd);
						if (ret == 2)
							LOGINFO("OPKONA: sent panel unblank notification\n");
						else
							LOGINFO("OPKONA: panel unblank notification failed\n");
					} else {
						LOGINFO("OPKONA: cannot open panel unblank notifier\n");
					}
				}
			}
"""
    if replacement in source:
        assert includes in source
    else:
        assert source.count(old)==1 and source.count(anchor)==1
        p.write_text(source.replace(old,includes,1).replace(anchor,replacement,1))
    print("OPKONA_WAKE_PASS: DRM unblank notification")

if __name__=="__main__":
    stage(sys.argv[1])
