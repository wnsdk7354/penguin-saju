"""Expected pillars from lunar_python for test cases.
Year/month pillars: feed lunar_python the birth instant in Beijing time (UTC+8).
Day/hour pillars: feed local mean solar time (KST + (lng-135)*4 min), sect 2 (통자시: 23시부터 다음날)."""
import json, datetime, random, sys
from lunar_python import Solar
from korean_lunar_calendar import KoreanLunarCalendar

random.seed(7)
cases = []
fixed = [(2024, 2, 4, 17, 26), (2024, 2, 4, 17, 28), (1990, 5, 15, 14, 30), (2000, 1, 1, 0, 10), (1988, 7, 1, 12, 0),
         (1999, 12, 31, 23, 50), (1955, 6, 1, 9, 0), (2026, 12, 5, 10, 0), (1912, 3, 3, 3, 3)]
for _ in range(300):
    y = random.randint(1901, 2049); m = random.randint(1, 12); d = random.randint(1, 28)
    fixed.append((y, m, d, random.randint(0, 23), random.randint(0, 59)))

DST = [(19480601, 19480913), (19490403, 19490911), (19500401, 19500910), (19510506, 19510909), (19550505, 19550909),
       (19560520, 19560930), (19570505, 19570922), (19580504, 19580921), (19590503, 19590920), (19600501, 19600918),
       (19870510, 19871011), (19880508, 19881009)]
def off(y, m, d):
    k = y * 10000 + m * 100 + d
    base = 510 if k < 19120101 or 19540321 <= k < 19610810 else 540
    return base + (60 if any(a <= k < b for a, b in DST) else 0)

lng = 126.98
for (y, m, d, h, mi) in fixed:
    wall = datetime.datetime(y, m, d, h, mi)
    utc = wall - datetime.timedelta(minutes=off(y, m, d))
    bj = utc + datetime.timedelta(hours=8)
    lm = utc + datetime.timedelta(minutes=540 + round((lng - 135) * 4))
    ec1 = Solar.fromYmdHms(bj.year, bj.month, bj.day, bj.hour, bj.minute, 0).getLunar().getEightChar()
    ec2 = Solar.fromYmdHms(lm.year, lm.month, lm.day, lm.hour, lm.minute, 0).getLunar().getEightChar()
    ec2.setSect(1)
    cases.append({'in': [y, m, d, h, mi], 'year': ec1.getYear(), 'month': ec1.getMonth(), 'day': ec2.getDay(), 'hour': ec2.getTime()})

# lunar conversion samples (KASI)
cal = KoreanLunarCalendar()
lun = []
for _ in range(200):
    y = random.randint(1900, 2049); m = random.randint(1, 12); d = random.randint(1, 29)
    cal.setLunarDate(y, m, d, False)
    s = cal.SolarIsoFormat()
    lun.append({'in': [y, m, d], 'out': s})
json.dump({'cases': cases, 'lunar': lun}, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
print(len(cases), 'cases')
