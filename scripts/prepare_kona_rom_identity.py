"""Detect installed ROM releases using read-only system/product/system_ext properties."""
from pathlib import Path
import sys
def stage(root):
    root=Path(root)
    sh=root/"vendor/recovery/FoxExtras/sbin/foxstart.sh"
    cpp=root/"bootable/recovery/twrp-functions.cpp"
    s=sh.read_text();c=cpp.read_text()
    def replace(src,a,b):
        if b in src:return src
        assert src.count(a)==1,(a,src.count(a))
        return src.replace(a,b,1)
    # Copy nested properties before unmounting system, then independently mount
    # mapped logical partitions if system has only mount-point directories.
    anchor='   PROP="$OUR_TMP/system_build_prop"\n   umount $S > /dev/null 2>&1'
    new=r'''   PROP="$OUR_TMP/system_build_prop"
   local kp part candidate kblock kdir suffix
   suffix=$(getprop ro.boot.slot_suffix)
   for part in product system_ext; do
      kp="$OUR_TMP/opkona_$part.prop"
      rm -f "$kp"
      for candidate in "$S/system/$part/etc/build.prop" "$S/system/$part/build.prop" "$S/$part/etc/build.prop" "$S/$part/build.prop"; do
         [ -f "$candidate" ] && { cp "$candidate" "$kp"; break; }
      done
      [ -s "$kp" ] && continue
      # Read from an already mounted partition, or mount the block read-only.
      if is_mounted "/$part"; then
         for candidate in "/$part/etc/build.prop" "/$part/build.prop"; do
            [ -f "$candidate" ] && { cp "$candidate" "$kp"; break; }
         done
      fi
      [ -s "$kp" ] && continue
      for kblock in "/dev/block/mapper/$part$suffix" "/dev/block/bootdevice/by-name/$part$suffix" "/dev/block/by-name/$part"; do
         [ -b "$kblock" ] || continue
         kdir="$OUR_TMP/opkona_mnt_$part"
         mkdir -p "$kdir"
         if mount -t erofs -o ro "$kblock" "$kdir" 2>/dev/null || mount -t ext4 -o ro,noload "$kblock" "$kdir" 2>/dev/null; then
            for candidate in "$kdir/etc/build.prop" "$kdir/build.prop"; do
               [ -f "$candidate" ] && { cp "$candidate" "$kp"; break; }
            done
            umount "$kdir"
         fi
         rmdir "$kdir" 2>/dev/null
         [ -s "$kp" ] && break
      done
   done
   umount $S > /dev/null 2>&1'''
    s=replace(s,anchor,new)
    anchor='   # query the build.prop\n   local tmp2=""'
    new=r'''   # Prefer specific forks over inherited LineageOS properties.
   local rom_name="" rom_version="" rom_key="" rom_prop="" rom_value=""
   for rom_key in ro.evolution.build.version ro.evolution.version ro.crdroid.build.version ro.crdroid.display.version ro.crdroid.version ro.derpfest.version ro.derpfest.build.version ro.derpfest.display.version ro.derp.version ro.lineage.build.version ro.lineage.version; do
      for rom_prop in "$OUR_TMP/opkona_product.prop" "$PROP" "$OUR_TMP/opkona_system_ext.prop"; do
         [ -f "$rom_prop" ] || continue
         rom_value=$(file_getprop "$rom_prop" "$rom_key")
         [ -n "$rom_value" ] || continue
         case "$rom_key" in
            ro.evolution.*) rom_name="Evolution X";;
            ro.crdroid.*) rom_name="crDroid";;
            ro.derpfest.*|ro.derp.*) rom_name="DerpFest";;
            ro.lineage.*) rom_name="LineageOS";;
         esac
         break 2
      done
   done
   local version_keys=""
   case "$rom_name" in
      crDroid) version_keys="ro.crdroid.build.version ro.crdroid.display.version";;
      "Evolution X") version_keys="ro.evolution.version ro.evolution.build.version";;
      DerpFest) version_keys="ro.derpfest.version ro.derpfest.build.version ro.derpfest.display.version";;
      LineageOS) version_keys="ro.lineage.build.version ro.lineage.version";;
   esac
   for rom_key in $version_keys; do
      for rom_prop in "$OUR_TMP/opkona_product.prop" "$PROP" "$OUR_TMP/opkona_system_ext.prop"; do
         [ -f "$rom_prop" ] || continue
         rom_value=$(file_getprop "$rom_prop" "$rom_key")
         case "$rom_key" in
            ro.crdroid.display.version) rom_value=$(printf '%s' "$rom_value" | sed -nE 's/^v([0-9]+([.][0-9]+)+)-[0-9]{8}$/\1/p');;
            ro.lineage.version) rom_value=$(printf '%s' "$rom_value" | sed -nE 's/^([0-9]+([.][0-9]+)+)-[0-9]{8}([0-9]{4})?-.+$/\1/p');;
            ro.evolution.build.version) rom_value=$(printf '%s' "$rom_value" | sed -nE 's/^EvolutionX-[0-9]+([.][0-9]+)*-[0-9]{8}-(kebab|instantnoodle|instantnoodlep|lemonades)-v?([0-9]+([.][0-9]+)*)(-.*)?$/\3/p');;
            ro.derpfest.build.version|ro.derpfest.display.version) rom_value=$(printf '%s' "$rom_value" | sed -nE 's/^DerpFest-v([0-9]+([.][0-9]+)*)(-.*)?$/\1/p');;
         esac
         if [ -n "$rom_value" ] && [ "${#rom_value}" -le 24 ] && printf '%s' "$rom_value" | grep -Eq '^[0-9]+([.][0-9]+)*$'; then
            rom_version="$rom_value"
            break 2
         fi
      done
   done
   # Only label stock OxygenOS from system-side evidence; never infer stock
   # just from the vendor fingerprint, which custom ROMs commonly inherit.
   if [ -z "$rom_name" ]; then
      local oxygen=$(file_getprop "$PROP" "ro.oxygen.version")
      local ota=$(file_getprop "$PROP" "ro.build.version.ota")
      local fp=$(file_getprop "$PROP" "ro.build.fingerprint")
      [ -z "$fp" ] && fp=$(file_getprop "$PROP" "ro.system.build.fingerprint")
      case "$ota:$oxygen:$fp" in
         OnePlus*Oxygen_*:[0-9]*:OnePlus/*) rom_name="OxygenOS"; rom_version="$oxygen";;
      esac
   fi
   $SETPROP orangefox.opkona.rom_name "$rom_name" > /dev/null 2>&1
   $SETPROP orangefox.opkona.rom_version "$rom_version" > /dev/null 2>&1
   # query the build.prop
   local tmp2=""'''
    s=replace(s,anchor,new)
    a='      [ -n "$V_PROP" ] && tmp3=$(file_getprop "$V_PROP" "ro.vendor.build.version.sdk") \n      [ -z "$tmp3" ] && ttmp3=$(file_getprop "$PROP" "ro.build.version.sdk")'
    b='      tmp3=$(file_getprop "$PROP" "ro.build.version.sdk")'
    s=replace(s,a,b)
    a='gui_msg(Msg("fox_custom_rom=* Custom ROM (SDK:{1}, {2})")(rom_sdk)(sdknum_to_text(rom_sdk).c_str()));'
    b='''const string name = TWFunc::Fox_Property_Get("orangefox.opkona.rom_name");
             const string version = TWFunc::Fox_Property_Get("orangefox.opkona.rom_version");
             const string label = version.empty() ? name : name + " " + version;
             if (!name.empty())
                 gui_print("* %s (SDK:%d, %s)\\n", label.c_str(), rom_sdk, sdknum_to_text(rom_sdk).c_str());
             else
                 '''+a
    c=replace(c,a,b)
    a='string propvalue = System_Property_Get("ro.build.display.id");'
    b='''string propvalue = Fox_Property_Get("orangefox.opkona.rom_name");
    const string version = Fox_Property_Get("orangefox.opkona.rom_version");
    if (!propvalue.empty() && !version.empty())
        propvalue += " " + version;
    if (propvalue.empty())
        propvalue = System_Property_Get("ro.build.display.id");'''
    c=replace(c,a,b)
    a="\telse {\n\t\t//remove periods from build display so it doesn't confuse the extension code\n\t\tpropvalue.erase(remove(propvalue.begin(), propvalue.end(), '.'), propvalue.end());\n\t}"
    c=replace(c,a,"    // Preserve release version dots in backup directory names.")
    sh.write_text(s);cpp.write_text(c)
    print("OPKONA_ROM_ID_PASS")
if __name__=="__main__":stage(sys.argv[1])
