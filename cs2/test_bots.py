"""5v5 机器人对局：统计下包、击杀位置和回合结果。timescale 3 加速。"""
import json, re, time
from collections import Counter
import driver
from vmaplib import HERE
def main(secs=52):
    lines=['jointeam 1 1','sleep 500','log on','mp_logdetail 3','mp_ignore_round_win_conditions 0','mp_roundtime 1.92','mp_roundtime_defuse 1.92','mp_freezetime 1','mp_round_restart_delay 2',
           'mp_maxrounds 60','mp_halftime 0','bot_difficulty 2','bot_quota_mode normal','bot_quota 10','sleep 300',*['bot_add_t']*5,*['bot_add_ct']*5,'sleep 800','mp_restartgame 1','sleep 1500','host_timescale 3',
           f'sleep {secs*1000}','host_timescale 1','bot_quota 0','bot_kick']
    t=driver.run('bots',lines,secs+25)
    (HERE/'logs/bots.log').write_text(t,encoding='utf-8')
    kills=re.findall(r'<(TERRORIST|CT)>" \[(-?\d+) (-?\d+) (-?\d+)\] killed ".*?<(TERRORIST|CT)>" \[(-?\d+) (-?\d+) (-?\d+)\]',t)
    out={'击杀':len(kills),'事件':Counter(re.findall(r'triggered "([A-Za-z_]+)"',t)),'包点':Counter(re.findall(r'at bombsite (\w)',t)),
         '交火':[[k[0],*map(int,k[1:4]),*map(int,k[5:8])] for k in kills]}
    (HERE/'result_bots.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf-8')
    print({k:v for k,v in out.items() if k!='交火'})
if __name__=='__main__': main()
