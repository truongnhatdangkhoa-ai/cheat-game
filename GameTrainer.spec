# Dùng chung cho GitHub Actions và build_exe.bat:  python -m PyInstaller GameTrainer.spec
import os
import sys

sys.path.insert(0, SPECPATH)
from version import VERSION

nums = tuple(int(x) for x in VERSION.split(".")) + (0,)
info = os.path.join(SPECPATH, "version_info.txt")
with open(info, "w", encoding="utf-8") as f:
    f.write("""VSVersionInfo(
  ffi=FixedFileInfo(filevers=%r, prodvers=%r),
  kids=[StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'Game Trainer (offline)'),
      StringStruct('FileVersion', '%s'),
      StringStruct('ProductName', 'Game Trainer'),
      StringStruct('ProductVersion', '%s')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""" % (nums, nums, VERSION, VERSION))

a = Analysis(["trainer.py"], pathex=[SPECPATH], hiddenimports=["selftest"],
             excludes=["PIL", "numpy"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="GameTrainer",
          console=False, upx=False, uac_admin=True, version=info)
