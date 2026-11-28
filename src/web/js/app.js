
'use strict';
const $=id=>document.getElementById(id);
const catalog=[{id:'cert-1',kind:'cert',title:'정보처리기사',category:'정보기술',description:'소프트웨어 개발 및 정보시스템 관련 국가기술자격입니다.',eligibility:'응시자격은 공식 안내에서 확인해 주세요.',deadline:'미확인',exam:'미확인',url:'https://www.q-net.or.kr/'},{id:'cert-2',kind:'cert',title:'빅데이터분석기사',category:'데이터 분석',description:'빅데이터 분석 관련 국가기술자격입니다.',eligibility:'응시자격은 공식 안내에서 확인해 주세요.',deadline:'미확인',exam:'미확인',url:'https://www.q-net.or.kr/'},{id:'comp-1',kind:'comp',title:'AI 아이디어 공모전 (예시)',category:'인공지능',description:'AI 활용 아이디어를 제안하는 가상 공모전 예시입니다.',eligibility:'예시 항목으로 실제 참가 자격이 없습니다.',deadline:'미확인',exam:'미확인',url:''},{id:'comp-2',kind:'comp',title:'캠퍼스 서비스 기획 공모전 (예시)',category:'서비스 기획',description:'대학생 대상 서비스 기획을 주제로 한 가상 공모전 예시입니다.',eligibility:'예시 항목으로 실제 참가 자격이 없습니다.',deadline:'미확인',exam:'미확인',url:''}];
const defaults={profile:null,bookmarks:[],events:[],academic:[]};let data=structuredClone(defaults),page='profile',category='cert',selectedId='cert-1',lastDetailSource='explore',editingId=null,eventReturn='home',viewDate=new Date();viewDate.setDate(1);let academicAttempt=0,profileReturn='home',myBookmarkKind='cert',homeView='upcoming',selectedDay=null,selectedScheduleId=null,editingAcademic=false;
function escapeHTML(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}function toast(s){$('toast').textContent=s;$('toast').classList.remove('hide');clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').classList.add('hide'),2300)}function navigate(to){if(!data.profile&&to!=='profile')to='profile';page=to;document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id===to));$('bottom').classList.toggle('hidden',to==='profile');document.querySelectorAll('.bottom button').forEach(x=>x.classList.toggle('active',x.dataset.page===to));$('scrollArea').scrollTop=0;if(to==='home')renderHome();if(to==='explore')renderExplore();if(to==='detail')renderDetail();if(to==='ai')renderAiProfile();if(to==='mypage')renderMyPage();if(to==='academic')renderAcademic();if(to==='scheduleDetail')renderScheduleDetail();}
function setCategory(k){category=k;$('certTab').classList.toggle('active',k==='cert');$('compTab').classList.toggle('active',k==='comp');$('submitCompetition').classList.toggle('hide',k==='cert');renderExplore()}function renderExplore(){let q=$('search').value.trim().toLowerCase();let list=catalog.filter(x=>x.kind===category&&(x.title+x.category+x.description).toLowerCase().includes(q));$('exploreResults').innerHTML=list.length?list.map(x=>`<div class="card"><div class="item"><div class="item-content"><span class="tag">${x.kind==='cert'?'자격증':'공모전'}</span> <span class="tag gray">${escapeHTML(x.category)}</span> <span class="tag warn">${x.live?'Supabase':'Demo'}</span><h3>${escapeHTML(x.title)}</h3><p>${escapeHTML(x.description)}</p><button class="btn alt small" onclick="openDetail('${x.id}','explore')">상세보기</button></div><span class="arrow">›</span></div></div>`).join(''):'<div class="empty"><strong>검색 결과가 없어요</strong>검색어를 바꿔 다시 찾아보세요.</div>'}
function openDetail(id,from){selectedId=id;lastDetailSource=from||page;navigate('detail')}function renderDetail(){let x=catalog.find(x=>x.id===selectedId);if(!x)return;let saved=data.bookmarks.includes(x.id);$('detailContent').innerHTML=`<div class="card"><span class="tag">${x.kind==='cert'?'국가자격증':'공모전'}</span> <span class="tag gray">${escapeHTML(x.category)}</span><span class="tag warn">${x.live?'Supabase':'Demo'}</span><h1 style="margin-top:15px">${escapeHTML(x.title)}</h1><p>${escapeHTML(x.description)}</p><h2>주요 일정</h2><div class="date-line"><span>접수 마감</span><strong>${escapeHTML(x.deadline)}</strong></div><div class="date-line"><span>${x.kind==='cert'?'시험일':'제출일'}</span><strong>${escapeHTML(x.exam)}</strong></div><h2>응시·참가 조건</h2><p>${escapeHTML(x.eligibility)}</p><h2>공식 정보</h2>${x.url?`<a class="link" target="_blank" rel="noopener noreferrer" href="${x.url}">공식 안내 사이트 확인 ↗</a>`:'<p>실제 공식 원문이 없는 예시 항목입니다.</p>'}</div>`;$('bookmarkDetail').textContent=saved?'♥ 관심 저장됨':'☆ 관심 저장'}function setMyBookmarkKind(k){myBookmarkKind=k;$('myCertTab').classList.toggle('active',k==='cert');$('myCompTab').classList.toggle('active',k==='comp');renderBookmarks()}
function renderMyPage(){const p=data.profile||{};$('myDisplayName').textContent=p.nickname||'SpecSignal 사용자';$('mySchool').textContent=p.school||'미입력';$('myMajor').textContent=p.major||'미입력';$('myCareer').textContent=p.career||'미입력';$('myStudy').textContent=p.study||'미입력';$('myPeriod').textContent=p.period||'미입력';$('myBookmarkCount').textContent=data.bookmarks.length;$('myEventCount').textContent=data.events.length;$('myAcademicCount').textContent=data.academic.length;renderBookmarks()}
function editMyProfile(){const p=data.profile||{};for(const k of ['nickname','school','major','career','study','period'])if($(k))$(k).value=p[k]||($(k).tagName==='SELECT'?$(k).options[0].value:'');profileReturn='mypage';navigate('profile')}
function renderBookmarks(){let list=data.bookmarks.map(id=>catalog.find(x=>x.id===id&&(x.live||x.real))||{id,kind:id.startsWith('cert-')?'cert':'comp',title:bookmarkTitles.get(id),unavailable:true}).filter(x=>x.kind===myBookmarkKind);$('bookmarksList').innerHTML=list.length?list.map(x=>`<div class="card"><span class="tag">${x.kind==='cert'?'자격증':'공모전'}</span><h3>${escapeHTML(x.title)}</h3><div class="row">${x.unavailable?'':`<button class="btn alt small" onclick="openDetail('${x.id}','mypage')">상세보기</button><button class="btn line small" onclick="openEvent('${x.id}')">일정 추가</button>`}<button class="btn line small" onclick="toggleBookmark('${x.id}')">저장 해제</button></div></div>`).join(''):'<div class="empty"><strong>저장한 항목이 없어요</strong>탐색 또는 AI 추천 화면에서 관심 항목을 저장해 보세요.</div>'}
function renderAiProfile(){$('aiProfile').textContent=`전공: ${data.profile.major} · 관심 직무: ${data.profile.career} · 하루 공부시간: ${data.profile.study} · 준비기간: ${data.profile.period}`}
function askSuggestion(text){$('aiQuestion').value=text;runRecommendation()}
function runRecommendation(){
 const q=$('aiQuestion').value.trim();
 if(!q){toast('추천받을 내용을 입력해 주세요.');return}
 const messages=$('chatMessages');
 const suggestions=messages.querySelector('.chat-suggestions');
 if(suggestions)suggestions.remove();
 messages.insertAdjacentHTML('beforeend',`<div class="bubble user">${escapeHTML(q)}</div><div class="bubble ai" id="aiTyping">추천 예시를 준비하고 있어요…</div>`);
 $('aiQuestion').value='';
 messages.scrollTop=messages.scrollHeight;
 const wantsComp=/공모전|아이디어|기획/.test(q);
 const x=catalog.find(i=>i.id===(wantsComp?'comp-1':'cert-1'));
 setTimeout(()=>{
   const loading=$('aiTyping');if(loading)loading.remove();
   messages.insertAdjacentHTML('beforeend',`<div class="chat-answer">
     <div class="bubble ai">현재 프로필의 <strong>${escapeHTML(data.profile.major)}</strong> 전공과 <strong>${escapeHTML(data.profile.career)}</strong> 관심 직무를 참고해 검토할 만한 항목을 준비했어요. 실제 추천 알고리즘이 아닌 고정 예시입니다.</div>
     <div class="card"><span class="tag warn">${x.live?'Supabase':'Demo'}</span><span class="tag">${wantsComp?'공모전':'자격증'}</span><h3>${escapeHTML(x.title)}</h3>
     <p>${escapeHTML(x.description)}</p><p class="small-muted">하루 ${escapeHTML(data.profile.study)} 학습 기준 · 공식 일정과 참가·응시 자격은 직접 확인 필요</p>
     <div class="row"><button class="btn small" onclick="openDetail('${x.id}','ai')">상세보기</button><button class="btn alt small" onclick="toggleBookmark('${x.id}')">♡ 관심 저장</button><button class="btn line small" onclick="openEvent('${x.id}')">＋ 일정 추가</button></div></div></div>`);
   messages.scrollTop=messages.scrollHeight;
 },500);
}
function openEvent(itemId){eventReturn=page==='scheduleDetail'?'home':page;editingId=null;editingAcademic=false;$('eventHeading').textContent='일정 추가';$('eventTitle').value='';$('eventEndDate').value='';$('eventDate').value=selectedDay&&page==='home'&&homeView==='calendar'?selectedDay:'';$('eventType').value='personal';$('deleteEvent').classList.add('hide');$('eventError').classList.add('hide');if(itemId&&typeof itemId==='string'){let x=catalog.find(i=>i.id===itemId);if(x){$('eventTitle').value=x.title+' 일정';$('eventType').value=x.kind}}navigate('event')}
function editEvent(id){let x=data.events.find(e=>e.id===id);if(!x)return;eventReturn='home';editingId=id;editingAcademic=false;$('eventHeading').textContent='일정 수정';$('eventTitle').value=x.title;$('eventDate').value=x.date;$('eventEndDate').value=x.endDate||'';$('eventType').value=x.type;$('deleteEvent').classList.remove('hide');$('eventError').classList.add('hide');navigate('event')}
function setHomeView(view){homeView=view;$('homeUpcomingPanel').classList.toggle('hide',view!=='upcoming');$('homeCalendarPanel').classList.toggle('hide',view!=='calendar');for(let [key,id] of [['upcoming','upcomingTab'],['calendar','calendarTab']]){$(id).classList.toggle('active',key===view);$(id).setAttribute('aria-selected',String(key===view))}renderHome()}
function showSchedule(id){selectedScheduleId=id;navigate('scheduleDetail')}
function scheduleById(id){return data.events.find(x=>x.id===id)||data.academic.find(x=>x.id===id)}
function renderScheduleDetail(){const x=scheduleById(selectedScheduleId);if(!x){navigate('home');return}const school=data.academic.some(a=>a.id===x.id);$('scheduleType').textContent=school?'학사일정':'내 일정';$('scheduleTitle').textContent=x.title;$('scheduleDate').textContent=x.endDate&&x.endDate!==x.date?x.date+' ~ '+x.endDate:x.date;$('scheduleDday').textContent=dday(x.date);$('scheduleCategory').textContent=school?'학교 학사일정':({cert:'자격증',comp:'공모전',personal:'개인 일정'}[x.type]||'개인 일정')}
function editSelectedSchedule(){const x=scheduleById(selectedScheduleId);if(!x)return;const school=data.academic.some(a=>a.id===x.id);if(!school){editEvent(x.id);return}editingId=x.id;editingAcademic=true;eventReturn='scheduleDetail';$('eventHeading').textContent='학사일정 수정';$('eventTitle').value=x.title;$('eventDate').value=x.date;$('eventEndDate').value=x.endDate||'';$('eventType').value='personal';$('deleteEvent').classList.remove('hide');$('eventError').classList.add('hide');navigate('event')}
function changeMonth(n){viewDate.setMonth(viewDate.getMonth()+n);selectedDay=dateKey(viewDate.getFullYear(),viewDate.getMonth(),1);renderHome()}
function dateKey(y,m,d){return `${y}-${String(m+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`}
function dday(date){let a=new Date(date+'T00:00:00'),b=new Date();b.setHours(0,0,0,0);let d=Math.round((a-b)/86400000);return d===0?'D-day':d>0?'D-'+d:'D+'+(-d)}
function scheduleItem(x){const school=!!x.schoolSchedule;const kind=school?'학사일정':({cert:'자격증',comp:'공모전',personal:'개인 일정'}[x.type]||'내 일정');return `<button class="schedule-item" onclick="showSchedule('${x.id}')"><span class="schedule-dday">${dday(x.date)}</span><span class="schedule-info"><strong>${escapeHTML(x.title)}</strong><small>${escapeHTML(x.endDate && x.endDate!==x.date ? x.date+' ~ '+x.endDate : x.date)} · ${kind}</small></span><span class="schedule-chevron">›</span></button>`}
function selectCalendarDay(key){selectedDay=key;renderHome()}
function renderCalendarDays(year,month,todayKey,events) {
 const start=new Date(year,month,1).getDay(),days=new Date(year,month+1,0).getDate();
 const first=dateKey(year,month,1),last=dateKey(year,month,days);
 const ranges=events.filter(x=>x.endDate>x.date&&x.date<=last&&x.endDate>=first).sort((a,b)=>a.date.localeCompare(b.date)||(a.endDate.localeCompare(b.endDate))||a.id.localeCompare(b.id));
 const laneEnds=[];
 const segments=ranges.map(event=>{
  let lane=laneEnds.findIndex(end=>end<event.date);if(lane<0)lane=laneEnds.length;
  laneEnds[lane]=event.endDate;return {...event,lane};
 });
 let html=['일','월','화','수','목','금','토'].map(x=>`<span class="cal-head">${x}</span>`).join('');
 for(let i=0;i<start;i++)html+='<span></span>';
 for(let day=1;day<=days;day++) {
  const key=dateKey(year,month,day),weekday=(start+day-1)%7;
  const active=events.filter(x=>x.date<=key&&(x.endDate||x.date)>=key);
  const singles=active.filter(x=>!x.endDate||x.endDate===x.date);
  const bars=segments.filter(x=>x.date<=key&&x.endDate>=key).map(x=>{
   const begins=x.date===key||day===1||weekday===0,ends=x.endDate===key||day===days||weekday===6;
   return `<span class="cal-range ${x.schoolSchedule?'school':'personal'} ${begins?'range-start':''} ${ends?'range-end':''}" style="--lane:${x.lane}" aria-hidden="true"></span>`;
  }).join('');
  const label=key+' 일정 보기'+(active.length?': '+active.map(x=>x.title).join(', '):'');
  html+=`<button class="cal-day ${key===selectedDay?'selected':''} ${key===todayKey?'today':''}" style="--range-lanes:${laneEnds.length}" onclick="selectCalendarDay('${key}')" aria-label="${escapeHTML(label)}" aria-pressed="${key===selectedDay}"><span class="cal-number">${day}</span>${bars}<span class="dots">${singles.some(x=>!x.schoolSchedule)?'<i></i>':''}${singles.some(x=>x.schoolSchedule)?'<i class="school"></i>':''}</span></button>`;
 }
 return html;
}
function renderHome(){const today=new Date(),todayKey=dateKey(today.getFullYear(),today.getMonth(),today.getDate());if(!selectedDay)selectedDay=todayKey;const combined=[...data.events.map(x=>({...x,schoolSchedule:false})),...data.academic.map(x=>({...x,schoolSchedule:true}))].sort((a,b)=>a.date.localeCompare(b.date));const upcoming=combined.filter(x=>(x.endDate||x.date)>=todayKey);$('homeUpcomingCount').textContent=combined.length;$('homeMonthCount').textContent=combined.filter(x=>x.date<=todayKey.slice(0,7)+'-31'&&(x.endDate||x.date)>=todayKey.slice(0,7)+'-01').length;$('homeNextDDay').textContent=upcoming.length?dday(upcoming[0].date):'-';$('homeNextTitle').textContent=upcoming.length?upcoming[0].title:'등록된 일정이 없어요';$('upcomingLabel').textContent=upcoming.length+'개';$('upcoming').innerHTML=upcoming.length?`<div class="schedule-list">${upcoming.map(scheduleItem).join('')}</div>`:'<div class="empty"><strong>다가오는 일정이 없어요</strong>오른쪽 아래 + 버튼으로 일정을 추가해 보세요.</div>';
 const y=viewDate.getFullYear(),m=viewDate.getMonth(),start=new Date(y,m,1).getDay(),days=new Date(y,m+1,0).getDate();$('monthLabel').textContent=`${y}년 ${m+1}월`;$('calendar').innerHTML=renderCalendarDays(y,m,todayKey,combined);const chosen=combined.filter(x=>x.date<=selectedDay&&(x.endDate||x.date)>=selectedDay);const [yy,mm,dd]=selectedDay.split('-');$('selectedDayLabel').textContent=`${Number(mm)}월 ${Number(dd)}일 일정`;$('selectedDayCount').textContent=chosen.length+'개';$('selectedDayEvents').innerHTML=chosen.length?`<div class="schedule-list">${chosen.map(scheduleItem).join('')}</div>`:'<div class="empty">선택한 날짜에 등록된 일정이 없어요.</div>';
}
function renderAcademic(){$('academicSchool').value=data.profile?.school||'';$('academicResult').innerHTML='';$('academicManual').classList.add('hide');renderAcademicSaved()}function loadAcademic(){let school=$('academicSchool').value.trim();if(!school){$('academicResult').innerHTML='<div class="notice error"><strong>학교를 입력해 주세요</strong>학사일정을 조회할 학교명이 필요합니다.</div>';return}$('academicResult').innerHTML='<div class="notice loading"><strong>학사일정 조회 중</strong>학교 공식 자료를 확인하고 있어요.</div>';setTimeout(()=>{if(page!=='academic')return;$('academicResult').innerHTML='<div class="notice error"><strong>학사일정을 불러오지 못했어요</strong>학교 공식 학사일정을 가져올 수 없습니다. 다시 시도하거나 아래에서 일정을 직접 입력해 주세요.<div class="row" style="justify-content:center;margin-top:12px"><button class="btn alt small" onclick="loadAcademic()">다시 시도</button><button class="btn small" onclick="showAcademicManual()">직접 입력</button></div></div>'},650)}function showAcademicManual(){$('academicManual').classList.remove('hide');$('academicTitle').focus()}function renderAcademicSaved(){$('academicSaved').innerHTML=data.academic.length?'<h2>직접 등록한 학사일정</h2><div class="card">'+data.academic.map(x=>`<div class="date-line"><div><strong>${escapeHTML(x.title)}</strong><div class="date">${escapeHTML(x.date)}</div></div><button class="btn line small" onclick="deleteAcademic('${x.id}')">삭제</button></div>`).join('')+'</div>':''}
function demoSubmit(){let name=$('submissionName').value.trim(),url=$('submissionUrl').value.trim(),file=$('submissionFile').files[0];if(!name||(!url&&!file)){$('submissionResult').innerHTML='<div class="notice error"><strong>필수 정보를 확인해 주세요</strong>공모전명과 공식 URL 또는 공고 파일이 필요합니다.</div>';return}if(url&&!/^https?:\/\//i.test(url)){$('submissionResult').innerHTML='<div class="notice error">http:// 또는 https://로 시작하는 주소를 입력해 주세요.</div>';return}$('submissionResult').innerHTML='<div class="notice"><strong>검수 대기 · 화면 예시</strong>입력 내용은 실제로 제출되지 않았습니다.</div>'}
(function init(){if(data.profile){$('nickname').value=data.profile.nickname||'';$('school').value=data.profile.school||'';$('major').value=data.profile.major||'';$('career').value=data.profile.career||'';$('study').value=data.profile.study||'2시간';$('period').value=data.profile.period||'평균';navigate('home')}else navigate('profile');renderExplore()})();


$('eventDate').previousElementSibling.textContent='시작일 *';
$('eventDate').insertAdjacentHTML('afterend','<label class="field" for="eventEndDate">종료일 (선택)</label><input class="input" id="eventEndDate" type="date"/><p class="small-muted">하루 일정은 종료일을 비워 두세요. 기간 일정은 종료일까지 포함합니다.</p>');
function validateEventDates(){
  const start=$('eventDate').value,end=$('eventEndDate').value;
  const error=$('eventError');
  const missing=!$('eventTitle').value.trim()||!start;
  const reversed=!!(start&&end&&end<start);
  error.textContent=missing?'일정명과 시작일을 입력해 주세요.':'종료일은 시작일과 같거나 이후여야 합니다.';
  error.classList.toggle('hide',!missing&&!reversed);
  return !missing&&!reversed;
}
