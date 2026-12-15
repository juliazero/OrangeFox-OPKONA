"""Correct width contracts and truncate long list labels without modifying file paths."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1])/"bootable/recovery"
changes={}
def edit(rel,a,b,count=1):
 p=root/rel;s=changes.get(p,p.read_text())
 if s.count(b)==count:return
 if s.count(a)!=count:raise SystemExit(f"Unexpected source: {rel}: {a[:80]}")
 changes[p]=s.replace(a,b)
edit("minuitwrp/graphics.cpp","if (measured_width > max_width) {","if (max_width > 0 && measured_width > max_width) {")
edit("minuitwrp/graphics.cpp","if (measured_width > max_width)\n        x_adj = max_width;","if (max_width > 0 && measured_width > max_width)\n        x_adj = max_width;")
edit("minuitwrp/graphics.cpp","s, vfont, measured_width + x, -1, gr_draw);","s, vfont, x_adj + x, -1, gr_draw);")
# Fit shared list text to the remaining row space, keeping the underlying
# filenames and selection paths completely unchanged.
edit("gui/scrolllist.cpp","#include <cmath>","#include <cmath>\n#include <algorithm>")
edit("gui/scrolllist.cpp","const float SCROLLING_SPEED_DECREMENT",'''// Display-only truncation, at UTF-8 character boundaries.
static std::string fit_list_label(const char* label, void* font, int width) {
    if (!label || !font || width <= 0) return {};
    std::string text(label);
    if (twrpTruetype::gr_ttf_measureEx(text.c_str(), font) <= width) return text;
    const std::string suffix = "...";
    const int suffixWidth = twrpTruetype::gr_ttf_measureEx(suffix.c_str(), font);
    if (suffixWidth > width) return {};
    size_t n = std::min(text.size(), size_t(std::max(0,
        twrpTruetype::gr_ttf_maxExW(text.c_str(), font, width - suffixWidth))));
    while (n > 0 && n < text.size() &&
           (static_cast<unsigned char>(text[n]) & 0xC0) == 0x80) --n;
    for (;;) {
        std::string result = text.substr(0, n) + suffix;
        if (twrpTruetype::gr_ttf_measureEx(result.c_str(), font) <= width) return result;
        if (!n) return {};
        --n;
        while (n > 0 && (static_cast<unsigned char>(text[n]) & 0xC0) == 0x80) --n;
    }
}

const float SCROLLING_SPEED_DECREMENT''')
edit("gui/scrolllist.cpp","int arrowX = mRenderW - groupOffset - 75;","int arrowX = mRenderX + mRenderW - groupOffset - 75;")
edit("gui/scrolllist.cpp","int textX = mRenderX + maxIconWidth + 5;",'''int textX = mRenderX + maxIconWidth + 5;
        int right = mRenderX + mRenderW - std::max(scale_theme_x(48),
                                                    hasScroll ? mFastScrollW + scale_theme_x(12) : 0);
        if (groupStatus > 0 && groupArrow && groupArrow->GetResource())
            right = std::min(right, mRenderX + mRenderW - groupOffset - 75 - scale_theme_x(12));
        const int textWidth = std::max(0, right - textX);
        if (!textWidth) return;
        const auto label = fit_list_label(text, mFont->GetResource(), textWidth);
        const auto detail = fit_list_label(addtext, mFont->GetResource(), textWidth);''')
edit("gui/scrolllist.cpp","textX, textY, text, mFont->GetResource(), mRenderW, TEXT_ONLY_RIGHT, 0","textX, textY, label.c_str(), mFont->GetResource(), textWidth, TEXT_ONLY_RIGHT, 0",2)
edit("gui/scrolllist.cpp","textX, textYt, addtext, mFont->GetResource(), mRenderW, TEXT_ONLY_RIGHT, 0","textX, textYt, detail.c_str(), mFont->GetResource(), textWidth, TEXT_ONLY_RIGHT, 0")
edit("gui/scrolllist.cpp","mLastHeaderValue.c_str(), mFont->GetResource(), mRenderW, TEXT_ONLY_RIGHT, 0","mLastHeaderValue.c_str(), mFont->GetResource(), std::max(1, mRenderW - IconOffsetX - 5 - scale_theme_x(48)), TEXT_ONLY_RIGHT, 0")
for p,s in changes.items():p.write_text(s)
print("OPKONA_TEXT_LAYOUT_PASS",len(changes))
