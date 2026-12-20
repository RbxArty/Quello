/* Copyright (c) 2026 Quello. All rights reserved. */
(function(){'use strict';
const copy={
en:{eyebrow:'GLOBAL ANALYTICS',title:'Quello ecosystem',intro:'Real data across every Quello server.',loading:'Loading…',empty:'No data for this period yet.',periods:{'24h':'24 hours','7d':'7 days','30d':'30 days','90d':'90 days','12m':'12 months','all':'All time','custom':'Custom range'},from:'From',to:'To',apply:'Apply',users:'Quello members',servers:'Connected servers',qotds:'Questions published',answers:'Answers',achievements:'Achievements unlocked',activeUsers:'Active members',activeServers:'Active servers',dau:'DAU',wau:'WAU',mau:'MAU',usersChart:'New members',serversChart:'Active servers',answersChart:'Answers',qotdsChart:'Questions published',achSection:'Achievements',achSectionSub:'Most earned across Quello',noAch:'No achievements earned yet.',png:'Download PNG',vs_prev:'vs previous period'},
ru:{eyebrow:'ГЛОБАЛЬНАЯ АНАЛИТИКА',title:'Экосистема Quello',intro:'Реальные данные со всех серверов Quello.',loading:'Загружаем…',empty:'За этот период пока нет данных.',periods:{'24h':'24 часа','7d':'7 дней','30d':'30 дней','90d':'90 дней','12m':'12 месяцев','all':'Всё время','custom':'Свой период'},from:'С',to:'По',apply:'Применить',users:'Участников Quello',servers:'Подключено серверов',qotds:'Вопросов опубликовано',answers:'Ответов',achievements:'Достижений получено',activeUsers:'Активных участников',activeServers:'Активных серверов',dau:'DAU',wau:'WAU',mau:'MAU',usersChart:'Новые участники',serversChart:'Активные серверы',answersChart:'Ответы',qotdsChart:'Опубликованные вопросы',achSection:'Достижения',achSectionSub:'Чаще всего получаемые в Quello',noAch:'Достижений пока нет.',png:'Скачать PNG',vs_prev:'по сравнению с прошлым периодом'},
de:{eyebrow:'GLOBALE ANALYTIK',title:'Quello-Ökosystem',intro:'Echte Daten von allen Quello-Servern.',loading:'Wird geladen…',empty:'Für diesen Zeitraum gibt es noch keine Daten.',periods:{'24h':'24 Stunden','7d':'7 Tage','30d':'30 Tage','90d':'90 Tage','12m':'12 Monate','all':'Gesamt','custom':'Eigener Zeitraum'},from:'Von',to:'Bis',apply:'Anwenden',users:'Quello-Mitglieder',servers:'Verbundene Server',qotds:'Veröffentlichte Fragen',answers:'Antworten',achievements:'Erhaltene Erfolge',activeUsers:'Aktive Mitglieder',activeServers:'Aktive Server',dau:'DAU',wau:'WAU',mau:'MAU',usersChart:'Neue Mitglieder',serversChart:'Aktive Server',answersChart:'Antworten',qotdsChart:'Veröffentlichte Fragen',achSection:'Erfolge',achSectionSub:'Am häufigsten in Quello verdient',noAch:'Noch keine Erfolge.',png:'PNG herunterladen',vs_prev:'im Vergleich zum Vorzeitraum'},
fr:{eyebrow:'ANALYTIQUE GLOBALE',title:'Écosystème Quello',intro:'Données réelles de tous les serveurs Quello.',loading:'Chargement…',empty:'Pas encore de données pour cette période.',periods:{'24h':'24 heures','7d':'7 jours','30d':'30 jours','90d':'90 jours','12m':'12 mois','all':'Tout','custom':'Personnalisée'},from:'Du',to:'Au',apply:'Appliquer',users:'Membres Quello',servers:'Serveurs connectés',qotds:'Questions publiées',answers:'Réponses',achievements:'Succès obtenus',activeUsers:'Membres actifs',activeServers:'Serveurs actifs',dau:'DAU',wau:'WAU',mau:'MAU',usersChart:'Nouveaux membres',serversChart:'Serveurs actifs',answersChart:'Réponses',qotdsChart:'Questions publiées',achSection:'Succès',achSectionSub:'Les plus obtenus sur Quello',noAch:'Aucun succès pour le moment.',png:'Télécharger PNG',vs_prev:'par rapport à la période précédente'},
it:{eyebrow:'ANALITICA GLOBALE',title:'Ecosistema Quello',intro:'Dati reali da tutti i server Quello.',loading:'Caricamento…',empty:'Ancora nessun dato per questo periodo.',periods:{'24h':'24 ore','7d':'7 giorni','30d':'30 giorni','90d':'90 giorni','12m':'12 mesi','all':'Sempre','custom':'Personalizzato'},from:'Dal',to:'Al',apply:'Applica',users:'Membri Quello',servers:'Server collegati',qotds:'Domande pubblicate',answers:'Risposte',achievements:'Traguardi ottenuti',activeUsers:'Membri attivi',activeServers:'Server attivi',dau:'DAU',wau:'WAU',mau:'MAU',usersChart:'Nuovi membri',serversChart:'Server attivi',answersChart:'Risposte',qotdsChart:'Domande pubblicate',achSection:'Traguardi',achSectionSub:'Più ottenuti su Quello',noAch:'Ancora nessun traguardo.',png:'Scarica PNG',vs_prev:'rispetto al periodo precedente'}};
const $=id=>document.getElementById(id);let lang='en';const t=k=>copy[lang][k]||copy.en[k]||k;
const PERIODS=['24h','7d','30d','90d','12m','all','custom'];
let currentPeriod='30d';let loadGeneration=0;
function apply(){$('analyticsEyebrow').textContent=t('eyebrow');$('analyticsTitle').textContent=t('title');$('analyticsIntro').textContent=t('intro');$('growthSubtitle').textContent=t('intro');$('usersChartTitle').textContent=t('usersChart');$('serversChartTitle').textContent=t('serversChart');$('answersChartTitle').textContent=t('answersChart');$('qotdsChartTitle').textContent=t('qotdsChart');$('achSectionTitle').textContent=t('achSection');$('achSectionSubtitle').textContent=t('achSectionSub');const pngBtn=$('analyticsPng');pngBtn.textContent=t('png');pngBtn.title=t('png');buildFilters();document.documentElement.lang=lang;}
function buildFilters(){const box=$('analyticsFilters');box.replaceChildren();for(const p of PERIODS){const b=document.createElement('button');b.type='button';b.className='analytics-filter'+(currentPeriod===p?' is-active':'');b.textContent=t('periods')[p];b.addEventListener('click',()=>{currentPeriod=p;$('customRange').classList.toggle('is-hidden',p!=='custom');if(p!=='custom')load();else{$('analyticsStatus').textContent='';if($('customFrom').value&&$('customTo').value)load();}});box.appendChild(b);}}
function statCard(label,value,delta){const card=document.createElement('article');card.className='profile-stat';const strong=document.createElement('strong');strong.textContent=Number(value||0).toLocaleString(lang);
if(delta){const em=document.createElement('em');em.className='analytics-delta'+(delta>=0?' up':' down');em.textContent=(delta>=0?'▲ +':'▼ −')+Math.abs(delta).toLocaleString(lang);card.appendChild(em);}
const span=document.createElement('span');span.textContent=label;card.append(strong,span);return card;}
function chart(container,series,accent){container.replaceChildren();const points=Array.isArray(series)?series:[];const max=Math.max(1,...points.map(p=>p.value));
if(!points.length){const p=document.createElement('p');p.className='profile-empty';p.textContent=t('empty');container.appendChild(p);return;}
for(const point of points){const bar=document.createElement('div');bar.className='analytics-bar';bar.style.height=Math.max(4,Math.round(point.value/max*100))+'%';bar.style.background=accent;const tip=document.createElement('span');tip.className='profile-chart-tip';tip.textContent=point.date+' — '+point.value.toLocaleString(lang);bar.appendChild(tip);container.appendChild(bar);}}
function render(data,prev){const box=$('analyticsStats');box.replaceChildren();const totals=data.totals||{};
const pt=prev&&prev.totals?prev.totals:null;
const deltaOf=key=>pt!==null?Math.round((Number(totals[key]||0)-Number(pt[key]||0))):null;
box.appendChild(statCard(t('users'),totals.users));
box.appendChild(statCard(t('servers'),totals.servers));
box.appendChild(statCard(t('qotds'),totals.qotds,deltaOf('qotds')));
box.appendChild(statCard(t('answers'),totals.answers,deltaOf('answers')));
box.appendChild(statCard(t('achievements'),totals.achievements));
box.appendChild(statCard(t('activeUsers'),totals.active_users,deltaOf('active_users')));
box.appendChild(statCard(t('activeServers'),totals.active_servers,deltaOf('active_servers')));
box.appendChild(statCard(t('dau'),totals.dau));
box.appendChild(statCard(t('wau'),totals.wau));
box.appendChild(statCard(t('mau'),totals.mau));
const growth=data.growth||{};
chart($('chartUsers'),growth.users,'linear-gradient(180deg,var(--accent),color-mix(in srgb,var(--accent) 25%,transparent))');
chart($('chartServers'),growth.servers,'linear-gradient(180deg,#5885ff,color-mix(in srgb,#5885ff 25%,transparent))');
chart($('chartAnswers'),growth.answers,'linear-gradient(180deg,#57d98e,color-mix(in srgb,#57d98e 25%,transparent))');
chart($('chartQotds'),growth.qotds,'linear-gradient(180deg,#f5b942,color-mix(in srgb,#f5b942 25%,transparent))');
const ach=$('analyticsAch');ach.replaceChildren();for(const item of Array.isArray(data.achievements)?data.achievements:[]){const chip=document.createElement('span');chip.className='profile-achievement';chip.textContent=String(item.key||'').replace(/[_-]+/g,' ').replace(/\b\w/g,c=>c.toUpperCase())+' · '+item.holders;ach.appendChild(chip);}if(!ach.children.length)ach.appendChild((()=>{const p=document.createElement('p');p.className='profile-empty';p.textContent=t('noAch');return p;})());
$('analyticsStatus').textContent='';}
let lastRender=null;
// Previous (equal-length) window for the delta chips; null when incomparable.
function prevRange(){
const D=n=>{const x=new Date();x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10);};
if(currentPeriod==='24h')return{from:D(-2),to:D(-1)};
if(currentPeriod==='7d')return{from:D(-14),to:D(-8)};
if(currentPeriod==='30d')return{from:D(-60),to:D(-31)};
if(currentPeriod==='90d')return{from:D(-180),to:D(-91)};
if(currentPeriod==='12m')return{from:D(-730),to:D(-366)};
return null;}
async function fetchAnalytics(base,url){const response=await fetch(url,{headers:{Accept:'application/json'},cache:'no-store'});if(!response.ok)throw new Error('analytics '+response.status);return response.json();}
async function load(){const base=(window.QUELLO_CONFIG&&window.QUELLO_CONFIG.API_BASE)||'';if(!base){$('analyticsStatus').textContent=t('empty');return;}
$('analyticsStatus').textContent=t('loading');
let url=base.replace(/\/$/,'')+'/public/analytics?period='+encodeURIComponent(currentPeriod);
let prevUrl=null;
if(currentPeriod==='custom'){const f=$('customFrom').value,to=$('customTo').value;if(!f||!to){$('analyticsStatus').textContent='';return;}url+='&from='+encodeURIComponent(f)+'&to='+encodeURIComponent(to);}
else{const pr=prevRange();if(pr)prevUrl=base.replace(/\/$/,'')+'/public/analytics?period=custom&from='+pr.from+'&to='+pr.to;}
const gen=++loadGeneration;try{
const data=await fetchAnalytics(base,url);
let prev=null;
if(prevUrl){try{prev=await fetchAnalytics(base,prevUrl);}catch(e){console.warn('Previous period fetch failed',e);}}
if(gen!==loadGeneration)return;lastRender={data:data,prev:prev};$('analyticsPng').hidden=false;render(data,prev);}catch(e){console.warn('Analytics load failed',e);if(gen===loadGeneration)$('analyticsStatus').textContent=t('empty');}}
function buildPng(){
const r=lastRender;if(!r)return;
const data=r.data,totals=data.totals||{},growth=data.growth||{},pt=r.prev&&r.prev.totals?r.prev.totals:null;
const c=document.createElement('canvas');c.width=1200;c.height=860;const g=c.getContext('2d');
g.fillStyle='#0f1117';g.fillRect(0,0,c.width,c.height);
g.fillStyle='#8b7cf6';g.font='600 22px Inter,system-ui,sans-serif';g.fillText(t('eyebrow'),56,66);
g.fillStyle='#f2f3f8';g.font='700 40px Inter,system-ui,sans-serif';g.fillText(t('title'),56,118);
g.fillStyle='#9aa0b4';g.font='400 20px Inter,system-ui,sans-serif';
g.fillText(t('intro')+' · '+t('periods')[currentPeriod]+' · '+new Date().toISOString().slice(0,10),56,152);
const rows=[[t('users'),totals.users],[t('servers'),totals.servers],[t('qotds'),totals.qotds],[t('answers'),totals.answers],[t('achievements'),totals.achievements],[t('activeUsers'),totals.active_users],[t('activeServers'),totals.active_servers],[t('dau'),totals.dau],[t('wau'),totals.wau],[t('mau'),totals.mau]];
rows.forEach((row,i)=>{const col=i%2,x=56+col*580,y=220+Math.floor(i/2)*62;
g.fillStyle='#1c1f2b';g.beginPath();g.roundRect(x,y-34,540,52,10);g.fill();
g.fillStyle='#9aa0b4';g.font='400 18px Inter,system-ui,sans-serif';g.fillText(row[0],x+20,y-2);
g.fillStyle='#f2f3f8';g.font='700 20px Inter,system-ui,sans-serif';g.textAlign='right';g.fillText(Number(row[1]||0).toLocaleString('en-US'),x+400,y-2);
if(pt&&['qotds','answers','active_users','active_servers'].some(k=>row[0]===t(k))){const key=row[0]===t('qotds')?'qotds':row[0]===t('answers')?'answers':row[0]===t('activeUsers')?'active_users':'active_servers';const d=Math.round((Number(totals[key]||0)-Number(pt[key]||0)));
g.fillStyle=d>=0?'#57d98e':'#ff7a7a';g.font='600 16px Inter,system-ui,sans-serif';g.fillText((d>=0?'▲ +':'▼ −')+Math.abs(d),x+520,y-2);g.fillStyle='#f2f3f8';g.font='700 20px Inter,system-ui,sans-serif';}
g.textAlign='left';});
const charts=[[t('answersChart'),growth.answers,'#57d98e'],[t('qotdsChart'),growth.qotds,'#f5b942'],[t('usersChart'),growth.users,'#8b7cf6'],[t('serversChart'),growth.servers,'#5885ff']];
charts.forEach((ch,i)=>{const col=i%2,x=56+col*580,y=560+Math.floor(i/2)*140;
g.fillStyle='#f2f3f8';g.font='600 20px Inter,system-ui,sans-serif';g.fillText(ch[0],x,y);
const points=Array.isArray(ch[1])?ch[1].slice(-24):[];
const max=Math.max(1,...points.map(p=>p.value));const bw=Math.min(20,Math.floor(480/Math.max(points.length,1)));
points.forEach((p,j)=>{const h=Math.max(3,Math.round(p.value/max*72));
g.fillStyle=ch[2];g.globalAlpha=0.85;g.fillRect(x+j*bw,y+14+(72-h),Math.max(2,bw-3),h);g.globalAlpha=1;});
if(!points.length){g.fillStyle='#9aa0b4';g.font='400 16px Inter,system-ui,sans-serif';g.fillText(t('empty'),x,y+40);}});
g.fillStyle='#9aa0b4';g.font='400 16px Inter,system-ui,sans-serif';g.fillText('quello.bot',56,836);
const a=document.createElement('a');a.download='quello-analytics-'+currentPeriod+'-'+new Date().toISOString().slice(0,10)+'.png';
a.href=c.toDataURL('image/png');a.click();}
const saved=(()=>{try{return localStorage.getItem('quello-site-language-v2')||'en';}catch(e){return'en';}})();lang=copy[saved]?saved:'en';apply();load();
$('customApply').addEventListener('click',load);
$('analyticsPng').addEventListener('click',buildPng);
})();
