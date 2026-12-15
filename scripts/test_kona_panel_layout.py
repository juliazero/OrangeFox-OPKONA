#!/usr/bin/env python3
"""Host test of real recovery scaling, touch mapping, edge swipe and panel modes."""
from pathlib import Path
import re,sys,tempfile,subprocess
root=Path(sys.argv[1])
rec=root/"bootable/recovery"
dt=root/"kernel/oneplus/sm8250-known-good/arch/arm64/boot/dts/vendor/oplus"
def extract(s,signature):
    a=s.index(signature); start=s.index("{",a);depth=1;i=start+1
    while depth:
        depth+=(s[i]=="{")-(s[i]=="}");i+=1
    return s[a:i]
# Panel modes audited against the pinned kernel source. Keep coordinate
# regression tests independent of the kernel checkout for prebuilt CI.
panels={
    "instantnoodle": [(1080,2400)],
    "instantnoodlep": [(1080,2376),(1440,3168)],
    "kebab": [(1080,2400)],
    "lemonades": [(1080,2400)],
}
if dt.is_dir():
    for name in panels:
        modes=set()
        for p in (dt/name).rglob("*.dtsi"):
            s=p.read_text(errors="replace")
            for w,h in re.findall(r"qcom,mdss-dsi-panel-width\s*=\s*<(\d+)>\s*;\s*qcom,mdss-dsi-panel-height\s*=\s*<(\d+)>",s):
                modes.add((int(w),int(h)))
        assert modes==set(panels[name]), (name,modes)
for name,modes in panels.items():
    print(name,modes)
assert (1440,3168) in panels["instantnoodlep"] and (1080,2376) in panels["instantnoodlep"]
assert (1080,2400) in panels["kebab"]
gui=(rec/"gui/gui.cpp").read_text()
events=(rec/"minuitwrp/events.cpp").read_text()
gesture=(rec/"gui/gesture.cpp").read_text()
anchor=gesture[gesture.index("if (w > 0 && w <= gr_fb_width())"):gesture.index("SetRenderPos(x, y, w, h);")]
assert "gr_fb_width() - w" in anchor
logic=gesture[gesture.index("const int dx = x - mStartX;"):gesture.index("#ifndef TW_NO_HAPTICS",gesture.index("const int dx = x - mStartX;"))]
cpp=r'''
#include <cassert>
#include <cstdlib>
#include <iostream>
using std::abs;
static float scale_theme_w=1,scale_theme_h=1;
int width,height;
int gr_fb_width(){return width;}
int gr_fb_height(){return height;}
struct Axis {int minimum,maximum;};
struct position {int x,y; Axis xi,yi;};
'''
cpp+="\n".join(extract(gui,x) for x in ('extern "C" void set_scale_values(', 'extern "C" int scale_theme_x(', 'extern "C" int scale_theme_y('))
cpp+="\n"+extract(events,"static int normalize_touch_endpoint(")+"\n"+extract(events,"static int vk_tp_to_screen(")
cpp+="\nint edge(int mMode,int w){ int x=-999; "+anchor+" return x; }\n"
cpp+="\nbool fires(int mMode,int mStartX,int mStartY,int x,int y,int mSensetivity){int mRenderY=0,mRenderH=height,center=height/2;bool vibrateLock=false;\n"+logic+" return true; } return false; }\n"
cpp+=r'''
void test(int w,int h,int rawmaxx,int rawmaxy){
    width=w;height=h;
    set_scale_values(float(w)/1080,float(h)/2400);
    int ew=scale_theme_x(96), sense=scale_theme_x(120);
    assert(edge(1,ew)==w-ew && edge(2,ew)==0);
    assert(scale_theme_y(2400)<=h && h-scale_theme_y(2400)<=1);
    assert(scale_theme_y(108)>0 && scale_theme_y(108)<h/10);
    position p{rawmaxx+1,rawmaxy+1,{0,rawmaxx},{0,rawmaxy}};
    int x,y;
    vk_tp_to_screen(&p,&x,&y);
    assert(x==w-1 && y==h-1);
    p.x=p.y=-1;vk_tp_to_screen(&p,&x,&y);assert(x==0 && y==0);
    assert(fires(1,w-1,h/2,w-1-sense,h/2,sense));
    assert(fires(2,0,h/2,sense,h/2,sense));
    assert(!fires(1,w-1,h/2,w-1-sense,h/2+sense+1,sense));
    assert(!fires(2,0,h/2,sense-1,h/2,sense));
    std::cout<<w<<"x"<<h<<" raw "<<rawmaxx<<","<<rawmaxy<<" edge="<<ew<<" travel="<<sense<<" PASS\n";
}
int main(){
'''
for w,h in sorted(set(m for modes in panels.values() for m in modes)):
    cpp+=f"test({w},{h},{w-1},{h-1}); test({w},{h},{w-2},{h-2});\n"
cpp+="test(1080,2376,1439,3167); test(1440,3168,1079,2375);\n}\n"
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"test.cpp";p.write_text(cpp)
    subprocess.run(["c++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(p.with_suffix(""))],check=True)
    subprocess.run([str(p.with_suffix(""))],check=True)
print("OPKONA_PANEL_LAYOUT_PASS")
