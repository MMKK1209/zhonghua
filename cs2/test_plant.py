"""玩家本人在 A、B 包点中心各下一次包，另在中庭试一次（应当下不了）。"""
import json, re
import driver
from vmaplib import HERE
SPOTS={'A':(-1300,600,2),'B':(1300,560,2),'mid(应失败)':(-250,-250,2)}
def main():
    out={}
    for n,(x,y,z) in SPOTS.items():
        t=driver.run('plant',['mp_ignore_round_win_conditions 0','mp_restartgame 1','sleep 2600','give weapon_c4','sleep 200',f'setpos_exact {x} {y} {z}','setang 40 0 0','sleep 300','slot5','sleep 1300',
            '+attack','sleep 4300','-attack','sleep 200',driver.mark('P_at'),'getpos_exact'],20)
        out[n]={'planted':'Planted_The_Bomb' in t,'site':re.findall(r'at bombsite (\w)',t)[-1:],'pos':driver.positions(t).get('at')}
        print(n,out[n])
    (HERE/'result_plant.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
if __name__=='__main__':
    driver.run('pre',[*driver.SETUP,'bot_quota 0','bot_kick','jointeam 2 1','sleep 800','log on'],10); main()
