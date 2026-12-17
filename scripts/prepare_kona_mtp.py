"""Fix legacy MTP descriptor ownership and duplicate storage registration."""
from pathlib import Path
import sys

CHANGES = (
    ("mtp/ffs/mtp_MtpServer.cpp",
     "controlFd = open(mtp_device, O_WRONLY);",
     "controlFd = open(mtp_device, O_RDWR);"),
    ("mtp/ffs/MtpDevHandle.cpp",
     "int MtpDevHandle::start(bool /* ptp */) {",
     """int MtpDevHandle::start(bool /* ptp */) {
    // The launcher already owns the exclusive legacy MTP descriptor.
    // Reopen only after close(), e.g. following a USB disconnect.
    if (mFd.get() >= 0) {
        return 0;
    }"""),
    ("mtp/ffs/MtpServer.cpp",
     """\tstd::lock_guard<std::mutex> lg(mMutex);
\tmDatabase->createDB(storage, storage->getStorageID());""",
     """\tstd::lock_guard<std::mutex> lg(mMutex);
\t// Repeated mount notifications must not create another database
\t// or send another StoreAdded event for the same storage ID.
\tfor (MtpStorage* existing : mStorages) {
\t\tif (existing->getStorageID() == storage->getStorageID()) {
\t\t\tif (existing != storage) delete storage;
\t\t\treturn;
\t\t}
\t}
\tmDatabase->createDB(storage, storage->getStorageID());"""),
)


def stage(root):
    recovery = Path(root) / "bootable/recovery"
    changes = {}
    for rel, old, new in CHANGES:
        path = recovery / rel
        source = path.read_text()
        if source.count(new) == 1:
            continue
        if source.count(old) != 1:
            raise ValueError(f"Unexpected MTP source: {path}")
        changes[path] = source.replace(old, new, 1)
    for path, source in changes.items():
        path.write_text(source)
    print(f"OPKONA_MTP_PASS: {len(changes)} files changed")


if __name__ == "__main__":
    stage(sys.argv[1])
