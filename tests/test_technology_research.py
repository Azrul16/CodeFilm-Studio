import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import technology_research as tech

class TechnologyResearchTests(unittest.TestCase):
    def test_aliases_do_not_confuse_related_names(self):
        self.assertEqual(tech.identify('JavaScript and React Native'),['javascript','react-native'])
        self.assertEqual(tech.identify('React Native and React use JavaScript; Java is different.'),['react-native','react','javascript','java'])
        self.assertEqual(tech.identify('PhoneGap and Palm Pilot; Django is outside this catalog.'),['cordova','palm'])

    def test_downloads_are_cached_and_reference_code_is_not_executed(self):
        def fetch(url,limit=0):
            if '.svg' in url:return b'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><path d="M0 0h20v20H0z"/></svg>',url
            if 'main.dart' in url:return b"// Copyright owner\nvoid main() => runApp(\n  const Text('Hello'),\n);",url
            return b'<html><h1>Official documentation</h1><script>hidden()</script></html>',url
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'report.json';cache=Path(d)/'cache'
            with patch.object(tech,'fetch',side_effect=fetch) as get:
                report=tech.research('Flutter',output,lambda _:None,cache)
                self.assertEqual(get.call_count,6)
            record=report['technologies'][0]
            self.assertTrue(Path(record['logo']).is_file())
            self.assertTrue(record['example'][0].startswith('void main'))
            self.assertTrue((Path(d)/'credits.txt').is_file())
            with patch.object(tech,'fetch',side_effect=AssertionError('Unexpected network')):
                again=tech.research('Flutter',output,lambda _:None,cache,False)
            self.assertTrue(all(r['status']=='cached' for r in again['technologies'][0]['resources']))
            self.assertNotIn('hidden()', (cache/'flutter/research-notes.txt').read_text())

    def test_offline_missing_assets_keep_script_and_warn(self):
        with tempfile.TemporaryDirectory() as d:
            report=tech.research('Flutter',Path(d)/'report.json',lambda _:None,Path(d)/'cache',False)
            self.assertNotIn('logo',report['technologies'][0])
            self.assertTrue(report['technologies'][0]['warnings'])
            board={'beats':[{'narration':'Flutter builds widgets.','visual':'pipeline'}, {'narration':'Its rendering engine draws pixels.','visual':'focus'}, {'narration':'An unrelated idea.','visual':'focus'}]}
            tech.enrich(board,report)
            self.assertTrue(board['beats'][0]['codeExample'])
            self.assertEqual(board['beats'][1]['technologies'][0]['id'],'flutter')
            self.assertEqual(board['beats'][2]['technologies'],[])

    def test_active_svg_is_rejected(self):
        with tempfile.TemporaryDirectory() as d, patch.object(tech,'fetch',return_value=(b'<svg><script>alert(1)</script></svg>','https://example.org')):
            record=tech.collect_one('dart',Path(d),True)
            self.assertNotIn('logo',record)
            self.assertTrue(any('active SVG' in warning for warning in record['warnings']))

if __name__=='__main__':unittest.main()
