import json,urllib.request,time,datetime,pathlib,collections
P=pathlib.Path(__file__).resolve().parent
C=json.loads((P/'config.json').read_text());BASE='https://fantasy.premierleague.com/api/'
def get(path):
 for attempt in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(BASE+path,headers={'User-Agent':'Smithman-League-HQ/2.0'}),timeout=35) as r:return json.load(r)
  except Exception:
   if attempt==2:raise
   time.sleep(3*(attempt+1))
boot=get('bootstrap-static/'); events={e['id']:e for e in boot['events']}; current=next((e['id'] for e in boot['events'] if e.get('is_current')),None) or next((e['id'] for e in boot['events'] if e.get('is_next')),1)
league=get(f"leagues-classic/{C['league_id']}/standings/?page_standings=1"); st=league['standings'];rows=list(st['results']);page=1
while st.get('has_next') and page<20:
 page+=1;st=get(f"leagues-classic/{C['league_id']}/standings/?page_standings={page}")['standings'];rows.extend(st['results'])
ids={r['entry'] for r in rows}; names={x['id']:x['web_name'] for x in boot['elements']}; teams={x['id']:x['name'] for x in boot['teams']}
# Fetch player live points once, and each manager's picks/history.
try:live={x['id']:x['stats']['total_points'] for x in get(f'event/{current}/live/')['elements']}
except Exception:live={}
players=[]
for r in rows:
 pid=r['entry'];history=get(f'entry/{pid}/history/').get('current',[])
 scores={x['event']:x['points'] for x in history};rankhist={}
 for gw in sorted(scores):
  rankhist[gw]=None
 try:picks=get(f'entry/{pid}/event/{current}/picks/')
 except Exception:picks={}
 pickslist=picks.get('picks',[]);capt=next((x for x in pickslist if x.get('is_captain')),None)
 played=sum(1 for x in pickslist if x.get('position',16)<=11 and x.get('element') in live and any(z.get('id')==x['element'] and z.get('minutes',0)>0 for z in []))
 # Event live stats carry minutes; use a separate dictionary below for accurate appearance count.
 players.append({'id':pid,'manager':r.get('player_name',''),'team':r.get('entry_name',''),'rank':r.get('rank'),'total':r.get('total',0),'gw_points':r.get('event_total',0),'scores':scores,'history':history,'picks':pickslist,'captain':names.get(capt['element'],'Unknown') if capt else 'Unavailable','captain_id':capt['element'] if capt else None,'captain_multiplier':capt.get('multiplier',1) if capt else 1,'active_chip':picks.get('active_chip'),'entry_history':picks.get('entry_history',{})})
try:live_rows=get(f'event/{current}/live/')['elements'];live_minutes={x['id']:x['stats'].get('minutes',0) for x in live_rows}
except Exception:live_minutes={}
for p in players:
 starters=[x for x in p['picks'] if x.get('position',16)<=11];p['played']=sum(live_minutes.get(x['element'],0)>0 for x in starters);p['remaining']=len(starters)-p['played'];p['captain_points']=live.get(p['captain_id'],0)*p['captain_multiplier'] if p['captain_id'] else 0
# Weekly position history computed from cumulative gameweek totals (rank ties share position).
for gw in range(1,current+1):
 vals=[]
 for p in players:
  h=next((x for x in p['history'] if x['event']==gw),None)
  if h:vals.append((p,h['total_points']))
 if len(vals)!=len(players):continue
 for p,pts in vals:p.setdefault('positions',{})[gw]=1+sum(other>pts for _,other in vals)
finished={gw for gw,e in events.items() if e.get('finished') and e.get('data_checked')}
awards=[]
def award(kind,period,points,winners,amount,confirmed):
 if not winners:return
 for p in winners:awards.append({'type':kind,'period':period,'points':points,'id':p['id'],'manager':p['manager'],'amount':round(amount/len(winners),4),'confirmed':confirmed})
for gw in range(1,39):
 scores=[(p,p['scores'].get(gw)) for p in players]
 if any(v is None for _,v in scores):continue
 mx=max(v for _,v in scores);award('GW winner',f'GW {gw}',mx,[p for p,v in scores if v==mx],C['prizes']['weekly'],gw in finished)
monthly=[]
for month,gws in C['months'].items():
 usable=[gw for gw in gws if gw<=current and all(gw in p['scores'] for p in players)]
 if not usable:continue
 vals=[(p,sum(p['scores'][gw] for gw in usable)) for p in players];mx=max(v for _,v in vals)
 complete=all(gw in finished for gw in gws)
 winners=[p for p,v in vals if v==mx]
 monthly.append({'month':month,'gws':usable,'leader_points':mx,'leaders':[p['manager'] for p in winners],'confirmed':complete})
 if complete:award('Monthly winner',month,mx,winners,C['prizes']['monthly'],True)
# Record prizes: provisional leader only; do not treat them as earned before season end.
weekrecords=[(p,gw,pts) for p in players for gw,pts in p['scores'].items() if gw in finished]
maxgw=max((x[2] for x in weekrecords),default=None);highgw=[p for p,gw,pts in weekrecords if pts==maxgw] if maxgw is not None else []
monthrecords=[(p,month,sum(p['scores'][gw] for gw in gws)) for month,gws in C['months'].items() if all(gw in finished for gw in gws) for p in players]
maxmonth=max((x[2] for x in monthrecords),default=None);highmonth=[p for p,m,pts in monthrecords if pts==maxmonth] if maxmonth is not None else []
ordered=sorted(players,key=lambda p:p['rank'] or 999);special=[('1st place',ordered[:1],C['prizes']['first']),('2nd place',ordered[1:2],C['prizes']['second']),('Second last',ordered[-2:-1],C['prizes']['second_last']),('Highest GW',list({p['id']:p for p in highgw}.values()),C['prizes']['highest_gw']),('Highest month',list({p['id']:p for p in highmonth}.values()),C['prizes']['highest_month'])]
if C.get('cup_winner_id'):special.append(('Cup winner',[p for p in players if p['id']==C['cup_winner_id']],C['prizes']['cup']))
for kind,winners,amount in special:award(kind,'Season',None,winners,amount,False)
for p in players:
 pa=[a for a in awards if a['id']==p['id']];p['confirmed']=round(sum(a['amount'] for a in pa if a['confirmed']),2);p['projected']=round(sum(a['amount'] for a in pa if not a['confirmed']),2);p['prize_breakdown']={kind:round(sum(a['amount'] for a in pa if a['type']==kind and a['confirmed']),2) for kind in ['GW winner','Monthly winner']}
# Previous gameweek movement is based on cumulative league position, not global FPL rank.
for p in players:
 pos=p.get('positions',{});prev=pos.get(str(current-1),pos.get(current-1));p['movement']=(prev-p['rank']) if isinstance(prev,int) and isinstance(p['rank'],int) else None
out={'league':league.get('league',{}).get('name','Smithman Invitational'),'updated':datetime.datetime.now(datetime.timezone.utc).isoformat(),'current_gw':current,'season':C['season'],'players':players,'awards':awards,'monthly':monthly,'prizes':C['prizes'],'finished_gws':sorted(finished),'note':'Live scores and awards are provisional until FPL confirms the gameweek. Monthly grouping follows config.json. Cup winner is manual.'}
(P/'data/dashboard.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print('Updated',len(players),'managers')
