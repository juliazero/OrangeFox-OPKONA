"""Preserve a complete dedicated recovery image across ROM installs.

The upstream post-install callback is not the common transaction boundary:
ORS may process multiple zips before invoking it. Use TWinstall_zip instead,
so GUI, sideload and ORS all observe reinstall errors before continuing.
Keep the upstream generic repacker for other layouts.
"""
from pathlib import Path
import sys
def stage(root):
    root=Path(root)
    rec=root/"bootable/recovery"
    src={
        rel:(rec/rel).read_text() for rel in
        ("twrpRepacker.cpp","twrpinstall/twinstall.cpp","orangefox.cpp")
    }
    def patch(rel,old,new):
        s=src[rel]
        if new in s:return
        assert s.count(old)==1,(rel,old,s.count(old))
        src[rel]=s.replace(old,new,1)
    patch("twrpRepacker.cpp","bool twrpRepacker::Flash_Current_Twrp() {\n",
          """bool twrpRepacker::Flash_Current_Twrp() {
#if defined(OF_AB_DEVICE_WITH_RECOVERY_PARTITION)
    if (TWFunc::Path_Exists("/sbin/opkona-reflash.sh")) {
        gui_print("Reinstalling the complete running OrangeFox image...\\n");
        std::string output;
        const int rc = TWFunc::Exec_Cmd("/sbin/opkona-reflash.sh manual", output, true);
        LOGINFO("%s\\n", output.c_str());
        if (rc != 0) {
            gui_print_color("error", "Recovery reinstall failed. Install the full OrangeFox ZIP or IMG before rebooting.\\n");
            return false;
        }
        gui_print("Both recovery partitions verified.\\n");
        return true;
    }
#endif
""")
    patch("twrpinstall/twinstall.cpp",
          "  std::string update_binary_name(UPDATE_BINARY_NAME);\n",
          """  // OPKONA: retain the exact installed recovery before the updater runs.
  // Never repack a new ramdisk around a potentially overwritten kernel/DT.
  const bool opkona_reflash =
      TWFunc::Path_Exists("/sbin/opkona-reflash.sh") &&
      DataManager::GetIntValue(TW_AUTO_REFLASHTWRP_VAR);
  bool opkona_preserved = false;
  auto preserve_opkona_recovery = [&]() {
      if (!opkona_reflash) return true;
      std::string output;
      const int rc = TWFunc::Exec_Cmd("/sbin/opkona-reflash.sh capture", output, true);
      LOGINFO("%s\\n", output.c_str());
      if (rc != 0) {
          gui_print_color("error", "Cannot preserve the running recovery. Install the full OrangeFox ZIP or IMG first, or explicitly disable automatic recovery reinstall. ROM not installed.\\n");
          return false;
      }
      opkona_preserved = true;
      return true;
  };

  std::string update_binary_name(UPDATE_BINARY_NAME);
""")
    patch("twrpinstall/twinstall.cpp",
          """				if (run_rom_scripts && TWFunc::Path_Exists(FOX_PRE_ROM_FLASH_SCRIPT)) {
					TWFunc::RunFoxScript(FOX_PRE_ROM_FLASH_SCRIPT, path);
\t  \t\t\t}

				ret_val = Run_Update_Binary(path, wipe_cache, UPDATE_BINARY_ZIP_TYPE);
""",
          """				if (run_rom_scripts && !preserve_opkona_recovery()) {
					ret_val = INSTALL_ERROR;
					run_rom_scripts = false;
					DataManager::SetValue(FOX_ZIP_INSTALLER_CODE, 0);
				} else {
					if (run_rom_scripts && TWFunc::Path_Exists(FOX_PRE_ROM_FLASH_SCRIPT)) {
						TWFunc::RunFoxScript(FOX_PRE_ROM_FLASH_SCRIPT, path);
					}
					ret_val = Run_Update_Binary(path, wipe_cache, UPDATE_BINARY_ZIP_TYPE);
				}
""")
    patch("twrpinstall/twinstall.cpp",
          '\t\t\tLOGINFO("AB zip\\n");\n',
          '\t\t\tif (!preserve_opkona_recovery()) return INSTALL_ERROR;\n\t\t\tLOGINFO("AB zip\\n");\n')
    patch("twrpinstall/twinstall.cpp",
          """  return ret_val;
}
""",
          """  // The actual common install boundary, including ADB sideload.
  // Do this even if OTA did not change recovery checksums: the next slot
  // might already have contained an older OrangeFox before the OTA.
  if (ret_val == INSTALL_SUCCESS && opkona_reflash &&
      (opkona_preserved || DataManager::GetIntValue(FOX_ZIP_INSTALLER_CODE) != 0)) {
      std::string output;
      // A late ROM classification may only recover an image that still
      // matches the running build. Never copy an unverified stock image.
      const char* command = opkona_preserved ? "/sbin/opkona-reflash.sh restore"
                                             : "/sbin/opkona-reflash.sh manual";
      const int rc = TWFunc::Exec_Cmd(command, output, true);
      LOGINFO("%s\\n", output.c_str());
      if (rc != 0) {
          gui_print_color("error", "ROM was installed, but recovery reinstall failed. Do NOT reboot until the full OrangeFox ZIP or IMG is installed.\\n");
          ret_val = INSTALL_ERROR;
      } else {
          TWFunc::IsRecoveryOverwritten(true);
          gui_print("Both recovery partitions verified.\\n");
      }
  }
  return ret_val;
}
""")
    patch("orangefox.cpp",
          "\tif (DataManager::GetIntValue(TW_AUTO_REFLASHTWRP_VAR) && TWFunc::IsRecoveryOverwritten()) {\n",
          "\t// Dedicated OPKONA reinstall already ran in TWinstall_zip and its\n\t// status was propagated to the GUI, ORS or minadbd caller.\n\tif (!TWFunc::Path_Exists(\"/sbin/opkona-reflash.sh\") && DataManager::GetIntValue(TW_AUTO_REFLASHTWRP_VAR) && TWFunc::IsRecoveryOverwritten()) {\n")
    for rel,s in src.items():
        p=rec/rel
        if p.read_text()!=s:p.write_text(s)
    asset=Path(__file__).with_name("assets")/"opkona-reflash.sh"
    target=root/"vendor/recovery/FoxExtras/sbin/opkona-reflash.sh"
    target.write_bytes(asset.read_bytes())
    target.chmod(0o755)
    print("OPKONA_REFLASH_STAGE_PASS")
if __name__=="__main__":stage(sys.argv[1])
