import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import run
from tools import ol

class TestWorktree(unittest.TestCase):
    def test_clean_removes_only_generated_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"repo"; build=root/"build"; build.mkdir(parents=True)
            (build/"fe").mkdir()
            (build/"fe"/"old.log").write_text("old")
            (root/"openlane/runs").mkdir(parents=True)
            (root/"rtl").mkdir()
            (root/"rtl/core.sv").write_text("rtl")
            pdk=Path(tmp)/"pdk"; pdk.mkdir()
            with patch.object(run,"ROOT",root), patch.object(run,"BUILD",build), \
                 patch.object(run,"git",return_value=""), patch.dict(os.environ,{"SKY130_PDK_ROOT":str(pdk)}):
                run.clean()
                run.clean()
            self.assertFalse(build.exists())
            self.assertFalse((root/"openlane/runs").exists())
            self.assertTrue((root/"rtl/core.sv").exists())
            self.assertTrue(pdk.is_dir())

    def test_tracked_output_refused(self):
        with patch.object(run,"git",return_value="build/tracked"):
            with self.assertRaisesRegex(ValueError,"tracked"):
                run.clean()

    def test_pinned_image_identifiers(self):
        image={"Id":"sha256:"+ol.IMAGE_ID,"Architecture":"amd64",
               "Os":"linux","RepoDigests":[ol.IMAGE]}
        ol.validate_image(image)
        ol.validate_image({**image,"Id":ol.IMAGE.split("@",1)[1]})
        for bad in ({"Id":"sha256:"+"0"*64},{"Architecture":"arm64"},
                    {"Os":"windows"},{"RepoDigests":["wrong"]}):
            with self.assertRaises(ValueError):
                ol.validate_image({**image,**bad})

    def test_migrate_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); build=root/"build"; legacy=build/"pdk"/ol.PDK
            legacy.mkdir(parents=True); (legacy/"sentinel").write_text("pdk")
            dest=root/"cache"/ol.PDK
            with patch.object(ol,"BUILD",build), patch.object(ol,"cache_root",return_value=dest), \
                 patch.object(ol,"validate_pdk",return_value=None), patch.dict(os.environ,{},clear=True):
                ol.migrate_legacy()
            self.assertFalse(legacy.exists())
            self.assertEqual((dest/"sentinel").read_text(),"pdk")
