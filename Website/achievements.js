/* Copyright (c) 2026 Quello. All rights reserved. */
/* achievements.js — Achievements page on the Quello website.
   Loads the public achievement catalogue and, for signed-in visitors,
   their own global progress. All data is inserted with textContent and
   DOM nodes only, like the other Quello pages. */
(function(){'use strict';
const copy={
en:{eyebrow:'QUELLO ACHIEVEMENTS',title:'Achievements',intro:'Collect banners for your Question of the Day activity. Unlocked achievements are announced in your DMs with their banner attached.',loading:'Loading achievements…',error:'Achievements could not be loaded. Try again later.',answers:'QOTD answers',streak:'Answer streak',unlockedStat:'Achievements unlocked',ofTotal:'of {total}',all:'All',signIn:'Sign in through the Dashboard to track your progress and unlock these banners.',signInBtn:'Sign in with Discord',locked:'Locked',unlockedLabel:'Unlocked',unlockedOn:'Unlocked {date}',progress:'{current}/{target}',pending:'Special achievement — conditions are not configured yet.',back:'← Back to Dashboard',cat_participation:'Participation',cat_consistency:'Consistency / Streaks',cat_special:'Special',cat_milestones:'Milestones',rar_common:'Common',rar_uncommon:'Uncommon',rar_rare:'Rare',rar_epic:'Epic',rar_legendary:'Legendary',rar_special:'Special',profilePublic:'Public profile',showAnswers:'Show QOTD answers',showQuestions:'Show published questions',showAchievements:'Show achievements',profileShare:'Share profile',profileCopied:'Profile link copied!',profileView:'Open public profile',profileId:'Discord ID'},
ru:{eyebrow:'ДОСТИЖЕНИЯ QUELLO',title:'Достижения',intro:'Собирай баннеры за активность в Вопросе дня. Полученные достижения приходят в личные сообщения вместе с их баннером.',loading:'Загружаем достижения…',error:'Не удалось загрузить достижения. Попробуй позже.',answers:'Ответы на QOTD',streak:'Серия ответов',unlockedStat:'Открыто достижений',ofTotal:'из {total}',all:'Все',signIn:'Войди через панель управления, чтобы отслеживать прогресс и открывать эти баннеры.',signInBtn:'Войти через Discord',locked:'Не открыто',unlockedLabel:'Открыто',unlockedOn:'Открыто {date}',progress:'{current}/{target}',pending:'Особое достижение — условия пока не настроены.',back:'← Назад к панели управления',cat_participation:'Участие',cat_consistency:'Регулярность / Серии',cat_special:'Особые',cat_milestones:'Рубежи',rar_common:'Обычное',rar_uncommon:'Необычное',rar_rare:'Редкое',rar_epic:'Эпическое',rar_legendary:'Легендарное',rar_special:'Особое',profilePublic:'Публичный профиль',showAnswers:'Показывать ответы на QOTD',showQuestions:'Показывать опубликованные вопросы',showAchievements:'Показывать достижения',profileShare:'Поделиться профилем',profileCopied:'Ссылка на профиль скопирована!',profileView:'Открыть публичный профиль',profileId:'Discord ID'},
de:{eyebrow:'QUELLO-ERFOLGE',title:'Erfolge',intro:'Sammle Banner für deine Aktivität bei der Frage des Tages. Freigeschaltete Erfolge werden als DM mit ihrem Banner zugestellt.',loading:'Erfolge werden geladen…',error:'Erfolge konnten nicht geladen werden. Versuche es später erneut.',answers:'QOTD-Antworten',streak:'Antwortserie',unlockedStat:'Freigeschaltete Erfolge',ofTotal:'von {total}',all:'Alle',signIn:'Melde dich über das Dashboard an, um deinen Fortschritt zu verfolgen und diese Banner freizuschalten.',signInBtn:'Mit Discord anmelden',locked:'Gesperrt',unlockedLabel:'Freigeschaltet',unlockedOn:'Freigeschaltet {date}',progress:'{current}/{target}',pending:'Besonderer Erfolg — Bedingungen sind noch nicht konfiguriert.',back:'← Zurück zum Dashboard',cat_participation:'Teilnahme',cat_consistency:'Beständigkeit / Serien',cat_special:'Besondere',cat_milestones:'Meilensteine',rar_common:'Gewöhnlich',rar_uncommon:'Ungewöhnlich',rar_rare:'Selten',rar_epic:'Episch',rar_legendary:'Legendär',rar_special:'Besonders',profilePublic:'Öffentliches Profil',showAnswers:'QOTD-Antworten anzeigen',showQuestions:'Veröffentlichte Fragen anzeigen',showAchievements:'Erfolge anzeigen',profileShare:'Profil teilen',profileCopied:'Profillink kopiert!',profileView:'Öffentliches Profil öffnen',profileId:'Discord-ID'},
fr:{eyebrow:'SUCCÈS QUELLO',title:'Succès',intro:'Collectionne les bannières grâce à ta participation aux Questions du jour. Les succès débloqués arrivent en MP avec leur bannière.',loading:'Chargement des succès…',error:'Impossible de charger les succès. Réessaie plus tard.',answers:'Réponses QOTD',streak:'Série de réponses',unlockedStat:'Succès débloqués',ofTotal:'sur {total}',all:'Tous',signIn:'Connecte-toi via le tableau de bord pour suivre ta progression et débloquer ces bannières.',signInBtn:'Se connecter avec Discord',locked:'Verrouillé',unlockedLabel:'Débloqué',unlockedOn:'Débloqué {date}',progress:'{current}/{target}',pending:'Succès spécial — conditions pas encore configurées.',back:'← Retour au tableau de bord',cat_participation:'Participation',cat_consistency:'Régularité / Séries',cat_special:'Spéciaux',cat_milestones:'Jalons',rar_common:'Commun',rar_uncommon:'Inhabituel',rar_rare:'Rare',rar_epic:'Épique',rar_legendary:'Légendaire',rar_special:'Spécial',profilePublic:'Profil public',showAnswers:'Afficher les réponses QOTD',showQuestions:'Afficher les questions publiées',showAchievements:'Afficher les succès',profileShare:'Partager le profil',profileCopied:'Lien du profil copié !',profileView:'Ouvrir le profil public',profileId:'ID Discord'},
it:{eyebrow:'TRAGUARDI QUELLO',title:'Traguardi',intro:'Colleziona i banner grazie alla tua attività nelle Domande del giorno. I traguardi sbloccati arrivano in DM con il loro banner.',loading:'Caricamento dei traguardi…',error:'Impossibile caricare i traguardi. Riprova più tardi.',answers:'Risposte QOTD',streak:'Serie di risposte',unlockedStat:'Traguardi sbloccati',ofTotal:'su {total}',all:'Tutti',signIn:'Accedi tramite la dashboard per monitorare i progressi e sbloccare questi banner.',signInBtn:'Accedi con Discord',locked:'Bloccato',unlockedLabel:'Sbloccato',unlockedOn:'Sbloccato {date}',progress:'{current}/{target}',pending:'Traguardo speciale — condizioni non ancora configurate.',back:'← Torna alla dashboard',cat_participation:'Partecipazione',cat_consistency:'Costanza / Serie',cat_special:'Speciali',cat_milestones:'Traguardi',rar_common:'Comune',rar_uncommon:'Non comune',rar_rare:'Raro',rar_epic:'Epico',rar_legendary:'Leggendario',rar_special:'Speciale',profilePublic:'Profilo pubblico',showAnswers:'Mostra risposte QOTD',showQuestions:'Mostra domande pubblicate',showAchievements:'Mostra traguardi',profileShare:'Condividi il profilo',profileCopied:'Link del profilo copiato!',profileView:'Apri il profilo pubblico',profileId:'ID Discord'}};
const RARITY_COLORS={common:'#9aa4b8',uncommon:'#57d98e',rare:'#5885ff',epic:'#a855f7',legendary:'#f5b942',special:'#8b5cf6'};
const RARITY_RANK={common:0,uncommon:1,rare:2,epic:3,legendary:4,special:5};
const CATEGORIES=['participation','consistency','special','milestones'];
const LOCALES={en:'en-GB',ru:'ru-RU',de:'de-DE',fr:'fr-FR',it:'it-IT'};
const $=id=>document.getElementById(id);
let lang='en';
try{const saved=localStorage.getItem('quello-site-language-v2');if(saved&&copy[saved])lang=saved;}catch(_){/* ignore */}
const t=k=>(copy[lang]&&copy[lang][k])||copy.en[k]||k;
const fmt=(key,vars)=>{let text=t(key);if(vars)Object.keys(vars).forEach(k=>{text=text.split('{'+k+'}').join(String(vars[k]));});return text;};
const API_BASE=(window.QUELLO_CONFIG&&window.QUELLO_CONFIG.API_BASE||'').replace(/\/+$/,'');
let catalog=null,progress=null,filter='all';

function applyStatic(){
  $('achEyebrow').textContent=t('eyebrow');
  $('achTitle').textContent=t('title');
  $('achIntro').textContent=t('intro');
  $('achDashboard').textContent=t('back');
  document.documentElement.lang=lang;
}
function status(message,isError){
  const box=$('achStatus');
  box.textContent=message||'';
  box.classList.toggle('profile-error',!!isError);
}
function sessionToken(){try{return localStorage.getItem('quello-dash-token')||'';}catch(_){return '';}}
function parseUnlockedAt(value){
  if(typeof value!=='string')return null;
  const parsed=new Date(value.includes('T')?value:value.replace(' ','T')+'Z');
  return isNaN(parsed.getTime())?null:parsed;
}
function fmtDate(date){try{return new Intl.DateTimeFormat(LOCALES[lang]||'en-GB',{day:'numeric',month:'long',year:'numeric'}).format(date);}catch(_){return '';}}
function localizeDate(value){const parsed=parseUnlockedAt(value);return parsed?fmtDate(parsed):'';}

function stat(label,value,suffix){
  const card=document.createElement('article');
  card.className='ach-stat';
  const strong=document.createElement('strong');
  strong.textContent=typeof value==='number'?value.toLocaleString(LOCALES[lang]||'en-GB'):String(value);
  if(suffix){const em=document.createElement('em');em.textContent=suffix;strong.appendChild(em);}
  const span=document.createElement('span');
  span.textContent=label;
  card.append(strong,span);
  $('achStats').appendChild(card);
}
function renderSignInCard(){
  const box=document.createElement('section');
  box.className='q-account-card ach-signin';
  const text=document.createElement('p');
  text.textContent=t('signIn');
  const link=document.createElement('a');
  link.className='q-account-button primary';
  link.href=(API_BASE||'')+'/auth/login';
  link.textContent=t('signInBtn');
  box.append(text,link);
  $('achStats').appendChild(box);
}
function renderStats(){
  const stats=$('achStats');
  stats.replaceChildren();
  if(!progress){renderSignInCard();return;}
  const total=Array.isArray(catalog)?catalog.length:0;
  const items=progress.progress||[];
  const unlocked=items.filter(item=>item.unlocked).length;
  stat(t('answers'),progress.metrics&&progress.metrics.answers||0);
  stat(t('streak'),progress.metrics&&progress.metrics.streak||0);
  const strongHolder=document.createElement('article');
  strongHolder.className='ach-stat';
  const strong=document.createElement('strong');
  strong.textContent=String(unlocked);
  const em=document.createElement('em');
  em.textContent=' '+fmt('ofTotal',{total:total});
  strong.appendChild(em);
  const span=document.createElement('span');
  span.textContent=t('unlockedStat');
  strongHolder.append(strong,span);
  stats.appendChild(strongHolder);
}
function renderTabs(){
  const tabs=$('achTabs');
  tabs.replaceChildren();
  const entries=[['all',t('all')]].concat(CATEGORIES.map(key=>[key,t('cat_'+key)]));
  for(const[key,label]of entries){
    const button=document.createElement('button');
    button.type='button';
    button.className='ach-tab';
    button.dataset.category=key;
    button.setAttribute('aria-pressed',String(filter===key));
    button.textContent=label;
    button.addEventListener('click',()=>{filter=key;renderTabs();renderGrid();});
    tabs.appendChild(button);
  }
}
function bannerImage(item){
  const wrap=document.createElement('div');
  wrap.className='ach-banner';
  const image=document.createElement('img');
  image.loading='lazy';
  image.alt=t('title')+' — '+item.name;
  image.src=API_BASE+((item.unlocked?item.banner:item.banner_locked)||('/assets/achievements/'+item.key+(item.unlocked?'.png':'-locked.png')));
  image.addEventListener('error',()=>{
    image.remove();
    if(!wrap.querySelector('.ach-missing')){
      const fallback=document.createElement('span');
      fallback.className='ach-missing';
      fallback.setAttribute('aria-hidden','true');
      fallback.classList.add('qi','qi-trophy');
      fallback.textContent='';
      wrap.appendChild(fallback);
    }
  });
  wrap.appendChild(image);
  return wrap;
}
function card(item){
  const card=document.createElement('article');
  card.className='ach-card'+(item.unlocked?' is-unlocked':'');
  card.style.setProperty('--ach-accent',RARITY_COLORS[item.rarity]||RARITY_COLORS.special);
  card.appendChild(bannerImage(item));
  const body=document.createElement('div');
  body.className='ach-body';
  const title=document.createElement('h3');
  title.textContent=item.name;
  const description=document.createElement('p');
  description.className='ach-desc';
  description.textContent=item.description;
  const meta=document.createElement('div');
  meta.className='ach-meta';
  const rarity=document.createElement('span');
  rarity.className='ach-rarity';
  const dot=document.createElement('span');
  dot.className='dot';
  rarity.appendChild(dot);
  rarity.appendChild(document.createTextNode(t('rar_'+(item.rarity||'special'))));
  const state=document.createElement('span');
  state.className='ach-state';
  state.textContent=item.unlocked?t('unlockedLabel'):t('locked');
  meta.append(rarity,state);
  body.append(title,description,meta);
  if(item.tracked&&item.target!=null&&!item.unlocked){
    const row=document.createElement('div');
    row.className='ach-progress';
    const track=document.createElement('div');
    track.className='track';
    const fill=document.createElement('div');
    fill.className='fill';
    const ratio=item.target>0?Math.min(Math.max(item.current/item.target,0),1):0;
    fill.style.width=(Math.round(ratio*1000)/10)+'%';
    track.appendChild(fill);
    const value=document.createElement('span');
    value.className='value';
    value.textContent=fmt('progress',{current:item.current,target:item.target});
    row.append(track,value);
    body.appendChild(row);
  }
  if(!item.active){
    const pending=document.createElement('p');
    pending.className='ach-pending';
    pending.textContent=t('pending');
    body.appendChild(pending);
  }
  if(item.unlocked&&item.unlocked_at){
    const date=document.createElement('span');
    date.className='ach-date';
    date.textContent=fmt('unlockedOn',{date:localizeDate(item.unlocked_at)});
    body.appendChild(date);
  }
  card.appendChild(body);
  return card;
}
function renderGrid(){
  const grid=$('achGrid');
  grid.replaceChildren();
  if(!catalog)return;
  const progressByKey={};
  if(progress&&Array.isArray(progress.progress)){
    for(const item of progress.progress)progressByKey[item.key]=item;
  }
  const items=catalog
    .filter(item=>filter==='all'||item.category===filter)
    .map(item=>{
      const state=progressByKey[item.key]||{};
      return{
        key:item.key,
        category:item.category,
        rarity:item.rarity,
        target:item.target,
        active:item.target!=null,
        name:(item.names&&(item.names[lang]||item.names.en))||item.key,
        description:(item.descriptions&&(item.descriptions[lang]||item.descriptions.en))||'',
        unlocked:!!state.unlocked,
        unlocked_at:state.unlocked_at||null,
        tracked:!!progress,
        current:typeof state.current==='number'?state.current:0,
        banner:item.banner,
        banner_locked:item.banner_locked,
      };
    });
  items.sort((a,b)=>{
    const ra=RARITY_RANK[a.rarity]!==undefined?RARITY_RANK[a.rarity]:9;
    const rb=RARITY_RANK[b.rarity]!==undefined?RARITY_RANK[b.rarity]:9;
    if(ra!==rb)return ra-rb;
    if(a.unlocked!==b.unlocked)return a.unlocked?-1:1;
    if(a.unlocked&&b.unlocked){
      const da=parseUnlockedAt(a.unlocked_at),db=parseUnlockedAt(b.unlocked_at);
      if(da&&db&&da.getTime()!==db.getTime())return db.getTime()-da.getTime();
    }
    const ra2=a.target?Math.min(a.current/a.target,1):0;
    const rb2=b.target?Math.min(b.current/b.target,1):0;
    if(ra2!==rb2)return rb2-ra2;
    return a.name.localeCompare(b.name,LOCALES[lang]||'en');
  });
  if(!items.length){
    const empty=document.createElement('p');
    empty.className='ach-empty';
    empty.textContent=t('error');
    grid.appendChild(empty);
    return;
  }
  for(const item of items)grid.appendChild(card(item));
}
async function fetchJson(path,withAuth,extra){
  const headers={Accept:'application/json','Content-Type':'application/json'};
  if(withAuth)headers.Authorization='Bearer '+sessionToken();
  const response=await fetch(API_BASE+path,Object.assign({headers,cache:'no-store'},extra||{}));
  if(withAuth&&response.status===401)return null;
  if(!response.ok)throw new Error('Request failed ('+response.status+')');
  return response.json();
}
function defaultDiscordAvatar(id){try{return 'https://cdn.discordapp.com/embed/avatars/'+(Number((BigInt(String(id))>>22n)%6n)||0)+'.png'}catch(_){return 'https://cdn.discordapp.com/embed/avatars/0.png';}}
function safeDiscordAsset(value,kind){if(typeof value!=='string')return null;try{const u=new URL(value);if(u.protocol!=='https:'||!['cdn.discordapp.com','media.discordapp.net'].includes(u.hostname))return null;if(kind==='avatar'&&!u.pathname.startsWith('/avatars/')&&!u.pathname.startsWith('/embed/avatars/'))return null;return u.href;}catch(_){return null;}}
let identity=null,privacy=null;
async function loadIdentity(){
  try{identity=await fetchJson('/api/profile',true);}catch(_){identity=null;}
  try{privacy=await fetchJson('/api/profile/privacy',true);}catch(_){privacy=null;}
  renderIdentity();
}
function renderIdentity(){
  const box=$('achIdentity');
  const session=sessionToken();
  if(!session||!identity){box.replaceChildren();box.hidden=true;return;}
  box.hidden=false;
  box.replaceChildren();
  const avatar=document.createElement('img');
  avatar.className='ach-avatar';
  avatar.alt='';
  avatar.referrerPolicy='no-referrer';
  avatar.src=safeDiscordAsset(identity.avatar,'avatar')||defaultDiscordAvatar(identity.user_id||'0');
  const who=document.createElement('div');
  who.className='who';
  const name=document.createElement('h2');
  name.textContent=String(identity.display_name||'Quello member');
  const small=document.createElement('small');
  small.textContent=t('profileId')+': '+String(identity.user_id||'');
  who.append(name,small);
  const actions=document.createElement('div');
  actions.className='ach-actions';
  if(privacy&&privacy.settings){
    const switches=document.createElement('div');
    switches.className='ach-privacy';
    [['is_public','profilePublic'],['show_answers','showAnswers'],['show_questions','showQuestions'],['show_achievements','showAchievements']].forEach(pair=>{
      const key=pair[0];
      const label=document.createElement('label');
      const input=document.createElement('input');
      input.type='checkbox';
      input.checked=!!privacy.settings[key];
      input.addEventListener('change',async()=>{
        input.disabled=true;
        try{
          const body=Object.assign({},privacy.settings);
          body[key]=input.checked;
          privacy=await fetchJson('/api/profile/privacy',true,{method:'PATCH',body:JSON.stringify(body)});
          renderIdentity();
        }catch(_){
          input.checked=!input.checked;
        }finally{
          input.disabled=false;
        }
      });
      label.append(input,document.createTextNode(t(pair[1])));
      switches.append(label);
    });
    actions.append(switches);
    if(privacy.settings.is_public&&privacy.profile_url){
      const row=document.createElement('div');
      row.className='ach-share-row';
      const share=document.createElement('button');
      share.className='q-account-button';
      share.type='button';
      share.textContent=t('profileShare');
      share.addEventListener('click',async()=>{
        try{await navigator.clipboard.writeText(privacy.profile_url);status(t('profileCopied'));}
        catch(_){status(privacy.profile_url);}
      });
      const view=document.createElement('a');
      view.className='q-account-button';
      view.href=privacy.profile_url;
      view.textContent=t('profileView');
      row.append(share,view);
      actions.append(row);
    }
  }
  box.append(avatar,who,actions);
}
async function load(){
  if(!API_BASE||/example\.com/i.test(API_BASE)){status(t('error'),true);return;}
  status(t('loading'));
  try{
    catalog=await fetchJson('/public/achievements/catalog',false);
    catalog=Array.isArray(catalog&&catalog.achievements)?catalog.achievements:null;
    const token=sessionToken();
    if(token){
      try{
        const data=await fetchJson('/api/profile/achievements',true);
        if(data&&Array.isArray(data.progress))progress=data;
      }catch(_){progress=null;}
      loadIdentity();
    }else{
      identity=null;privacy=null;renderIdentity();
    }
    status('');
    renderStats();
    renderTabs();
    renderGrid();
  }catch(error){
    console.warn('Achievements load failed',error);
    status(t('error'),true);
  }
}
applyStatic();
load();
})();
