"""만세력 엔진 검증: lunar_python(중국 만세력 라이브러리)과 한국천문연구원 음력표로 만든 기댓값과 비교한다.
기댓값은 tools/make_expect.py가 만든다. 실행: python -m unittest tests.test_engine
"""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))
import engine  # noqa: E402

E = json.loads((ROOT / 'tests' / 'expect.json').read_text(encoding='utf-8'))


class EngineTest(unittest.TestCase):
    def test_pillars(self):
        bad = []
        for c in E['cases']:
            y, m, d, h, mi = c['in']
            r = engine.calc(y, m, d, h, mi, lng=126.98, gender='M')
            got = {k: (r['P'][k]['h'] if r['P'][k] else '') for k in ('year', 'month', 'day', 'hour')}
            for k in got:
                if got[k] != c[k]:
                    bad.append(f"{c['in']} {k} got {got[k]} exp {c[k]}")
        self.assertEqual(bad, [], '\n'.join(bad[:20]))

    def test_lunar(self):
        bad = []
        for l in E['lunar']:
            y, m, d = l['in']
            s = '%04d-%02d-%02d' % engine.lunar_to_solar(y, m, d, False)
            if s != l['out']:
                bad.append(f'lunar {l["in"]} got {s} exp {l["out"]}')
            back = engine.solar_to_lunar(*map(int, l['out'].split('-')))
            if not back or (back['y'], back['m'], back['d']) != (y, m, d):
                bad.append(f'back {l["out"]}')
        self.assertEqual(bad, [], '\n'.join(bad[:20]))

    def test_known_days(self):
        self.assertEqual(engine.day_pillar_of(2000, 1, 1)['ko'], '무오')
        self.assertEqual(engine.day_pillar_of(2000, 1, 7)['ko'], '갑자')
        r = engine.calc(2000, 1, 7, 12, 0, lng=126.98, gender='F')
        self.assertEqual([r['P'][k]['h'] for k in ('year', 'month', 'day', 'hour')], ['己卯', '丁丑', '甲子', '庚午'])

    def test_month_starts(self):
        s = engine.month_starts_of(2026)
        self.assertEqual((s[0].month, s[0].day), (2, 4))      # 입춘
        self.assertEqual((s[10].month, s[10].day), (12, 7))   # 대설

    def test_no_gender_no_daeun(self):
        r = engine.calc(1990, 5, 15, None, None)
        self.assertIsNone(r['P']['hour'])
        self.assertEqual(r['daeun'], [])


if __name__ == '__main__':
    unittest.main()
