"""Real black-box tests of the reviewed Python record application template."""
import tempfile
import unittest
from pathlib import Path
from forge_app import RecordStore, load_spec, validate_record

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.store=RecordStore(Path(self.t.name)/'records.sqlite',load_spec())
        self.addCleanup(self.store.close)
        self.fields=load_spec()['fields']
        self.valid={f['key']:('2026-11-30' if f['type']=='date' else 12 if f['type']=='number' else 'Sample') for f in self.fields}

    def test_crud_persists(self):
        uid=self.store.add(self.valid)
        self.assertEqual(len(self.store.list()),1)
        self.assertTrue(self.store.update(uid,{self.fields[0]['key']:'Changed'}))
        self.assertEqual(self.store.list()[0][self.fields[0]['key']],'Changed')
        self.assertTrue(self.store.delete(uid))
        self.assertFalse(self.store.list())

    def test_search_and_import_export(self):
        self.store.add(self.valid)
        self.assertEqual(len(self.store.list(str(self.valid[self.fields[0]['key']]))),1)
        out=Path(self.t.name)/'backup.json'
        self.assertEqual(self.store.export(out),1)
        self.assertEqual(self.store.import_records(out),1)
        self.assertEqual(len(self.store.list()),2)

    def test_unknown_fields_rejected(self):
        with self.assertRaises(ValueError):validate_record(load_spec(),{**self.valid,'__weird__':1})

    def test_invalid_required_values_rejected(self):
        required=[f['key'] for f in self.fields if f['required']]
        if required:
            with self.assertRaises(ValueError):
                self.store.add({**self.valid,required[0]:None})
        else:
            all_empty={f['key']:None for f in self.fields}
            self.assertGreater(self.store.add(all_empty),0)

if __name__=='__main__': unittest.main()
