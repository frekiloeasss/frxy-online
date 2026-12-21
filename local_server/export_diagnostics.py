"""Local operator export; no network endpoint exposes IP/MAC records."""
import argparse
import datetime
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from network_diagnostics import export,address

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--db',type=Path,default=ROOT/'data/network-diagnostics.sqlite3')
    parser.add_argument('--match')
    parser.add_argument('--ip')
    args=parser.parse_args()
    stamp=datetime.datetime.now(datetime.timezone.utc).astimezone(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y%m%d-%H%M%S-%f')
    folder=ROOT/'exports'/stamp
    folder.mkdir(parents=True)
    csv=folder/'network-diagnostics.csv'
    count=export(args.db,csv,args.match,args.ip)
    conditions=["kind='client_sample'"]
    values=[]
    if args.match:
        conditions.append('match_id=?');values.append(args.match)
    if args.ip:
        conditions.append('source_ip=?');values.append(address(args.ip))
    groups={}
    with closing(sqlite3.connect(args.db)) as db:
        db.row_factory=sqlite3.Row
        for row in db.execute('SELECT * FROM network_events WHERE '+' AND '.join(conditions)+' ORDER BY server_time,id',values):
            key=(row['user_id'],row['match_id'],row['device_id'],row['source_ip'])
            groups[key]=dict(user_id=row['user_id'],match_id=row['match_id'],device_id=row['device_id'],
                source_ip_observed=row['source_ip'],source_port_observed=row['source_port'],server_time=row['server_time'],
                sample=json.loads(row['details']))
    result=dict(rows=count,clients=list(groups.values()),note='Client IP/MAC are self-reported; RTT includes HTTP and server time, not ICMP. Failure ratio is HTTP request failure ratio, not packet loss.')
    (folder/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    lines=['联机诊断摘要','服务器看到的连接源 IP 与客户端上报网卡信息分开记录。',
        'RTT 为战斗 HTTP 往返耗时；HTTP 请求失败率不等于网络丢包率。','MAC 可能受系统限制或随机化，不用于身份验证。','']
    for item in groups.values():
        body=item['sample'];m=body['metrics'];device=body['device'];rtt=m['rtt_ms']
        lines.extend(['用户 %s / 对局 %s'%(item['user_id'],item['match_id']),
            '设备标识：'+item['device_id'],'服务器看到来源：%s:%s'%(item['source_ip_observed'],item['source_port_observed']),
            '客户端本地/远端 socket：%s / %s'%(m['local'],m['peer']),
            'MAC 状态：'+device['mac_status'],'网卡：'+json.dumps(device['interfaces'],ensure_ascii=False),
            'RTT 最近/平均/P95/最大（毫秒）：%s / %s / %s / %s'%(rtt['last'],rtt['average'],rtt['p95'],rtt['maximum']),
            '抖动（毫秒）：%s；服务端处理平均（毫秒）：%s'%(rtt['jitter'],m['server_ms']['average']),
            'HTTP 成功/失败：%s / %s；连接建立次数：%s'%(m['exchanges'],m['failures'],m['connections']),
            '最近错误：%s；上次错误：%s；对局状态：%s / %s'%(m['error_type'],m['last_error_type'],m['battle_status'],m['battle_error']),''])
    (folder/'联机诊断摘要.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
    (ROOT/'latest-export.txt').write_text(str(folder),encoding='utf8')
    print(json.dumps(dict(rows=count,clients=len(groups),folder=str(folder)),ensure_ascii=False))

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf8')
    main()
