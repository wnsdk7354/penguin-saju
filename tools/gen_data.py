import json, datetime, sys
from korean_lunar_calendar import KoreanLunarCalendar
from lunar_python import Solar

EPOCH = datetime.datetime(1970, 1, 1)

# 12 jie (month-start terms), Beijing time from lunar_python -> UTC epoch minutes
JIE = ['立春', '惊蛰', '清明', '立夏', '芒种', '小暑', '立秋', '白露', '寒露', '立冬', '大雪', '小寒']
seen = {}
for y in range(1899, 2052):
    lunar = Solar.fromYmd(y, 6, 1).getLunar()
    for name, s in lunar.getJieQiTable().items():
        n = name
        if n not in JIE:
            # lunar_python uses pinyin keys for some boundary terms
            alias = {'XIAO_HAN': '小寒', 'LI_CHUN': '立春', 'JING_ZHE': '惊蛰', 'DA_XUE': '大雪'}
            n = alias.get(name)
            if n is None:
                continue
        dt = datetime.datetime(s.getYear(), s.getMonth(), s.getDay(), s.getHour(), s.getMinute(), s.getSecond())
        utc = dt - datetime.timedelta(hours=8)
        mins = int((utc - EPOCH).total_seconds() // 60)
        seen[(n, s.getYear(), s.getMonth())] = (mins, JIE.index(n))

terms = sorted(set(seen.values()))
terms = [t for t in terms if datetime.datetime(1900, 1, 1) <= EPOCH + datetime.timedelta(minutes=t[0]) <= datetime.datetime(2051, 1, 1)]
# check order: index should increase by 1 mod 12 each step
for a, b in zip(terms, terms[1:]):
    assert (a[1] + 1) % 12 == b[1], (a, b)
first_idx = terms[0][1]
term_mins = [t[0] for t in terms]

# Korean lunar table (KASI based)
cal = KoreanLunarCalendar()
d = datetime.date(1900, 1, 31)
end = datetime.date(2050, 11, 18)
years = {}
prev = None
while d <= end:
    cal.setSolarDate(d.year, d.month, d.day)
    key = (cal.lunarYear, cal.lunarMonth, cal.isIntercalation)
    if key != prev:
        ly = years.setdefault(cal.lunarYear, {'start': (d - datetime.date(1970, 1, 1)).days, 'months': []})
        ly['months'].append([cal.lunarMonth, 1 if cal.isIntercalation else 0, 0])
        prev = key
    years[cal.lunarYear]['months'][-1][2] += 1
    d += datetime.timedelta(days=1)

lunar = []
for y in sorted(years):
    ms = years[y]['months']
    if len([m for m in ms if not m[1]]) != 12:
        continue  # incomplete last year
    leap = next((m[0] for m in ms if m[1]), 0)
    bits = ''.join('1' if m[2] == 30 else '0' for m in ms)
    lunar.append([y, years[y]['start'], leap, int(bits, 2), len(ms)])

json.dump({'jieFirst': first_idx, 'jie': term_mins, 'lunar': lunar}, open(sys.argv[1], 'w'), separators=(',', ':'))
print('terms', len(term_mins), 'first', first_idx, EPOCH + datetime.timedelta(minutes=term_mins[0]), 'lunar years', lunar[0][0], lunar[-1][0])
