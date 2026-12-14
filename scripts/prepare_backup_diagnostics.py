#!/usr/bin/env python3
"""Check path/stat failures before archive creation uses stale stat data."""
from pathlib import Path
import sys

HELPER = r'''// OPKONA: check the listed path at archive time, not only at enumeration.
static int opkona_backup_lstat(const std::string& path, struct stat* st) {
    if (path.empty() || path.find('\0') != std::string::npos) {
        errno = EINVAL;
        return -1;
    }
    if (path.size() >= PATH_MAX) {
        errno = ENAMETOOLONG;
        return -1;
    }
    return lstat(path.c_str(), st);
}

'''
OLD = '''\t\t\tstrcpy(buf, TarList->at(i).fn.c_str());
\t\t\tlstat(buf, &st);'''
NEW = r'''            const std::string& entry = TarList->at(i).fn;
            const char* buf = entry.c_str();
            if (opkona_backup_lstat(entry, &st) != 0) {
                const int error = errno;
                LOGERR("Backup: cannot stat listed path '%s': %s (%d)\n",
                       buf, strerror(error), error);
                gui_err("backup_error=Error creating backup.");
                return -1;
            }'''
LOG_OLD = r'''			if (addFile(buf, include_root_dir) != 0) {
				LOGINFO("Error adding file '%s' to '%s'\n", buf, tarfn.c_str());'''
LOG_NEW = r'''            errno = 0;
			if (addFile(buf, include_root_dir) != 0) {
                const int error = errno;
                LOGERR("Backup: cannot add '%s' to '%s': %s (%d)\n",
                       buf, tarfn.c_str(),
                       error ? strerror(error) : "archive error without errno", error);'''

def stage(root):
    p = Path(root) / "bootable/recovery/twrpTar.cpp"
    s = p.read_text()
    if HELPER in s:
        if NEW not in s or LOG_NEW not in s:
            raise ValueError("Incomplete backup diagnostic stage")
        print("Backup diagnostic patch already staged")
        return
    a = s.index("int twrpTar::tarList(")
    b = s.index("\nvoid* twrpTar::createList(", a)
    section = s[a:b]
    for old in ("\tchar buf[PATH_MAX];\n", OLD, LOG_OLD):
        if section.count(old) != 1:
            raise ValueError("Unexpected archive source anchor")
    section = section.replace("\tchar buf[PATH_MAX];\n", "", 1)
    section = section.replace(OLD, NEW, 1).replace(LOG_OLD, LOG_NEW, 1)
    p.write_text(s[:a] + HELPER + section + s[b:])
    print("Backup path/stat/errno diagnostics staged")

if __name__ == "__main__":
    stage(sys.argv[1])
