"""Run with Python, Tk and tkinterdnd2 in a desktop session."""
import os
import tempfile
import unittest
from unittest.mock import patch

class WorkspaceTest(unittest.TestCase):
    def test_caption_autosave(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, LOCALAPPDATA=t):
            import desktop as ui
            with patch.object(ui,'HOME',ui.Path(t)),patch.object(ui,'CFG',ui.Path(t)/'preferences.json'):
                w=ui.TkinterDnD.Tk()
                w.withdraw()
                errors=[]
                try:
                    app=ui.Studio(w)
                    w.report_callback_exception=lambda typ,exc,tb:errors.append(repr(exc))
                    app.demo()
                    w.update()
                    app.dst.insert('1.0','Hello')
                    w.update()
                    app.showrow(1)
                    app.showrow(0)
                    w.after(650)
                    w.update()
                    self.assertFalse(errors)
                    self.assertIsNone(app.timer)
                    app.open(app.path)
                    w.update()
                    self.assertEqual(app.dst.get('1.0','end-1c'),'Hello')
                    app.switch()
                    w.update()
                    self.assertFalse(errors)
                finally:w.destroy()

if __name__=='__main__':unittest.main()
