"""Compile and exercise the actual overlay lifecycle, including duplicate requests."""
from pathlib import Path
import subprocess
import sys
import tempfile
from prepare_kona_theme_reload import stage, PATCH

root = Path(sys.argv[1])
repo = root / "bootable/recovery"
source = repo / "gui/pages.cpp"
with tempfile.TemporaryDirectory(prefix="opkona-theme-") as tmp:
    target = Path(tmp) / "bootable/recovery/gui/pages.cpp"
    target.parent.mkdir(parents=True)
    target.write_bytes(subprocess.check_output(
        ["git", "-C", str(repo), "show", "HEAD:gui/pages.cpp"]))
    stage(tmp)
    first = target.read_bytes()
    stage(tmp)
    assert target.read_bytes() == first
    text = source.read_text()
    assert text.count(PATCH) == 1
    begin = text.index("int PageSet::SetOverlay(Page* page)")
    end = text.index("\nconst ResourceManager*", begin)
    method = text[begin:end]
    harness = r"""
#include <cassert>
#include <string>
#include <vector>
#define LOGERR(...) do {} while(0)
struct Page {
    std::string name;
    int activations=0, notifications=0;
    std::string GetName() { return name; }
    void SetPageFocus(int focus) { if (focus) ++activations; }
    void NotifyVarChange(const char*, const char*) { ++notifications; }
};
struct PageSet {
    Page *mCurrentPage=nullptr, *mCurrentOverlay=nullptr;
    std::vector<Page*> mOverlays;
    int SetOverlay(Page*);
};
""" + method + r"""
int main() {
    Page main{"main"}, apply{"apply_changes"}, other{"other"};
    PageSet set;
    set.mCurrentPage=&main;
    assert(set.SetOverlay(&apply)==0);
    for(int i=0;i<10;++i) assert(set.SetOverlay(&apply)==0);
    assert(apply.activations==1 && apply.notifications==1);
    assert(set.mOverlays.size()==1);
    assert(set.SetOverlay(nullptr)==0);
    assert(set.SetOverlay(&apply)==0);
    assert(apply.activations==2 && apply.notifications==2);
    assert(set.SetOverlay(nullptr)==0);
    assert(set.SetOverlay(&other)==0);
    assert(set.SetOverlay(&other)==0);
    assert(other.notifications==2 && set.mOverlays.size()==1);
    assert(set.SetOverlay(nullptr)==0);
    assert(set.mCurrentOverlay==nullptr && set.mOverlays.empty());
}
"""
    cpp = Path(tmp) / "test.cpp"
    exe = Path(tmp) / "test"
    cpp.write_text(harness)
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("OPKONA_THEME_RELOAD_REGRESSION_PASS: pristine replay, idempotency, repeated apply, reopen, unrelated overlay")
