"""Regression tests for the actual staged MTP functions."""
from pathlib import Path
import subprocess
import sys
import tempfile
from prepare_kona_mtp import stage, CHANGES

root = Path(sys.argv[1])
repo = root / "bootable/recovery"
with tempfile.TemporaryDirectory(prefix="opkona-mtp-") as tmp:
    tree = Path(tmp)
    files = []
    for rel, old, new in CHANGES:
        target = tree / "bootable/recovery" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(
            ["git", "-C", str(repo), "show", "HEAD:" + rel]))
        files.append(target)
        assert (repo / rel).read_text().count(new) == 1
    stage(tree)
    first = [p.read_bytes() for p in files]
    stage(tree)
    assert [p.read_bytes() for p in files] == first
    # Failed validation must not partially apply the patch.
    files[0].write_text("unexpected source")
    before = [p.read_bytes() for p in files]
    try:
        stage(tree)
    except ValueError:
        assert [p.read_bytes() for p in files] == before
    else:
        raise AssertionError("Unexpected MTP source accepted")

    server = (repo / "mtp/ffs/MtpServer.cpp").read_text()
    a = server.index("void MtpServer::addStorage(")
    b = server.index("MtpStorage* MtpServer::getStorage", a)
    dev = (repo / "mtp/ffs/MtpDevHandle.cpp").read_text()
    c = dev.index("int MtpDevHandle::start(")
    d = dev.index("bool MtpDevHandle::writeDescriptors", c)
    harness = r"""
#include <cassert>
#include <mutex>
#include <vector>
#include <algorithm>
#include <cerrno>
#include <fcntl.h>
struct MtpStorage {
    unsigned id;
    static int destroyed;
    unsigned getStorageID() { return id; }
    ~MtpStorage() { ++destroyed; }
};
int MtpStorage::destroyed=0;
struct DB {
    int created=0;
    void createDB(MtpStorage*, unsigned) { ++created; }
};
struct MtpServer {
    std::mutex mMutex;
    DB db;
    DB* mDatabase=&db;
    std::vector<MtpStorage*> mStorages;
    int added=0, removed=0;
    void addStorage(MtpStorage*);
    void removeStorage(MtpStorage*);
    void sendStoreAdded(unsigned) { ++added; }
    void sendStoreRemoved(unsigned) { ++removed; }
};
static int opens=0;
static bool busy=false;
static int mock_open(const char*, int flags) {
    ++opens;
    assert(flags==O_RDWR);
    if(busy) { errno=EBUSY; return -1; }
    busy=true;
    return 7;
}
#define open mock_open
#ifndef TEMP_FAILURE_RETRY
#define TEMP_FAILURE_RETRY(x) (x)
#endif
constexpr char mtp_dev_path[]="/dev/mtp_usb";
struct FD {
    int value=7;
    int get() const { return value; }
    operator int() const { return value; }
    void reset(int n=-1) {
        if(value>=0) busy=false;
        value=n;
    }
};
struct MtpDevHandle { FD mFd; int start(bool); void close(); };
""" + server[a:b] + dev[c:d] + r"""
int main() {
    MtpServer s;
    auto p=new MtpStorage{65538};
    s.addStorage(p);
    for(int i=0;i<5;++i) s.addStorage(new MtpStorage{65538});
    s.addStorage(p);
    assert(s.mStorages.size()==1 && s.db.created==1 && s.added==1);
    assert(MtpStorage::destroyed==5);
    s.addStorage(new MtpStorage{65539});
    assert(s.mStorages.size()==2 && s.added==2);
    s.removeStorage(p);
    delete p;
    s.addStorage(new MtpStorage{65538});
    assert(s.mStorages.size()==2 && s.db.created==3 && s.added==3 && s.removed==1);
    for(auto x:s.mStorages) delete x;
    MtpDevHandle h;
    busy=true;
    assert(h.start(false)==0 && opens==0 && h.mFd.get()==7);
    h.close();
    assert(h.mFd.get()==-1 && !busy);
    assert(h.start(false)==0 && opens==1 && h.mFd.get()==7);
    assert(h.start(false)==0 && opens==1);
    h.close();
    busy=true;
    assert(h.start(false)==-1 && opens==2);
}
"""
    cpp = tree / "test.cpp"
    exe = tree / "test"
    cpp.write_text(harness)
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-pthread", str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("OPKONA_MTP_REGRESSION_PASS: unique IDs, separate storage, remove/readd, descriptor reuse, reconnect, failure, pristine replay")
