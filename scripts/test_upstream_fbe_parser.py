"""Host-test the actual staged upstream fscrypt option parser with donor fstab inputs.

No device, userdata, HAL or key material is accessed. Android logging and
Split are replaced by small host adapters; the policy parser and mode tables
are extracted verbatim. This is a parser test, not a decryption test.
"""
from pathlib import Path
import subprocess,sys,tempfile
from audit_fstab import parse

root=Path(sys.argv[1])
repo=Path(__file__).resolve().parents[1]
src=(root/"system/extras/libfscrypt/fscrypt.cpp").read_text()
hdr=(root/"system/extras/libfscrypt/include/fscrypt/fscrypt.h").read_text()
def section(s,a,b):
    start=s.index(a)
    return s[start:s.index(b,start)]
modes=section(src,"struct ModeLookupEntry {","static bool LookupModeById(")
parser=section(src,"bool ParseOptionsForApiLevel(unsigned int first_api_level, const std::string& options_string,","static std::string PolicyDebugString(")
options=section(hdr,"struct EncryptionOptions {","struct EncryptionPolicy {")
pre=r'''
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <linux/fscrypt.h>
using namespace std::string_literals;
#define FSCRYPT_MODE_AES_256_HEH 126
#define FSCRYPT_MODE_PRIVATE 127
#define __ANDROID_API_Q__ 29
#define LOG(x) std::cerr
namespace android { namespace base {
std::vector<std::string> Split(const std::string& s,const std::string& delim) {
    std::vector<std::string> out;
    size_t pos=0,n;
    while ((n=s.find(delim,pos))!=std::string::npos) {
        out.push_back(s.substr(pos,n-pos));pos=n+delim.size();
    }
    out.push_back(s.substr(pos));
    return out;
}
}}
'''
cases=[
    (29,"ice",1,127,0,False),
    (30,"ice",2,127,2,False),
    (29,"ice:aes-256-cts",1,127,0,False),
    (29,"aes-256-xts:aes-256-cts:v1",1,1,0,False),
    (30,"aes-256-xts:aes-256-cts:v1",1,1,2,False),
    (29,"aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+wrappedkey_v0",2,1,10,True),
    (30,"aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+wrappedkey_v0",2,1,10,True),
]
# Real historical donor files: retain distinction between standalone wrappedkey
# (fstab flag, not handled inside ParseOptions) and an explicit v2 flag.
donor_rows=0
for path in sorted((repo/"reference-images/donors").rglob("*")):
    if not path.is_file() or path.name not in ("recovery.fstab","twrp.flags"):continue
    try: rows=parse(path)
    except ValueError as e:
        if str(e).endswith("no userdata entry"):continue
        raise
    for row in rows:
        value=row["options"].get("fileencryption","")
        if not value:continue
        if row["format_family"]=="legacy-ice":
            cases.append((29,value,1,127,0,False))
        elif row["format_family"]=="explicit-v2":
            cases.append((30,value,2,1,10,True))
        else:continue
        donor_rows+=1
import json
body='int main(){ EncryptionOptions o;\n'
for i,(api,value,ver,mode,flags,wrapped) in enumerate(cases,1):
    body+=f'assert(ParseOptionsForApiLevel({api},{json.dumps(value)},&o)); assert(o.version=={ver} && o.contents_mode=={mode} && o.flags=={flags} && o.use_hw_wrapped_key=={str(wrapped).lower()}); // case {i}\n'
body+='assert(!ParseOptionsForApiLevel(30,"aes-256-xts:aes-256-cts:v2+unknown",&o));\n'
body+='assert(!ParseOptionsForApiLevel(30,"aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+emmc_optimized",&o));\n'
body+='}\n'
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"parser.cpp";exe=Path(d)/"parser"
    p.write_text(pre+options+modes+parser+body)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print(f"OPKONA_FBE_PARSER_PASS: {len(cases)} positive, 2 negative, {donor_rows} donor rows")
