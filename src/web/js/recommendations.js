'use strict';

let recommendationBusy=false, recommendationHistory=[], recommendationOwner=academicToken, recommendationConversation=null;
const initialQuestionPlaceholder=$('aiQuestion').placeholder;
const initialSuggestions=document.querySelector('#chatMessages .chat-suggestions')?.outerHTML||'';
const chatIntro='<div class="bubble ai">전공·관심 직무와 등록한 일정을 바탕으로 실제 자격증·공모전을 찾아드려요. 원하는 분야나 준비 가능한 기간을 알려주세요.</div>'+initialSuggestions;
$('chatMessages').innerHTML=chatIntro;
document.querySelector('#ai .chat-note').innerHTML='<span class="tag">Gemini AI</span><span>공식 자격증 API · 수집한 공모전 · 내 일정 기반</span>';
$('aiQuestion').maxLength=1500;
const sendRecommendationButton=document.querySelector('#ai .chat-compose button');
$('aiQuestion').addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();runRecommendation();}});

function clearRecommendationChat() {
  if(recommendationBusy)return;
  recommendationHistory=[];recommendationOwner=academicToken;$('chatMessages').innerHTML=chatIntro;
  recommendationConversation=null;
  $('aiQuestion').value='';
  $('aiQuestion').placeholder=initialQuestionPlaceholder;
}
const previousAiProfile=renderAiProfile;
renderAiProfile=function () {
  if(recommendationOwner!==academicToken)clearRecommendationChat();
  previousAiProfile();
};

function recommendedCatalogItem(item) {
  const existing=catalog.find(x=>x.id===item.id);
  if(existing)return existing;
  // Use server-validated metadata even if an independent catalog fetch has failed.
  const mapped=item.kind==='cert'?{...item,live:true,deadline:'상세 일정에서 확인',exam:'상세 일정에서 확인'}:
    {...item,real:true,categories:item.categories||[],deadline:item.deadline||'미정',exam:item.deadline||'미정',createdAt:'',imageUrl:''};
  catalog.push(mapped);return mapped;
}

function renderRecommendationCard(item) {
  recommendedCatalogItem(item);
  const plan=item.planning;
  const conflictList=(events,label)=>events.length?`<p class="recommendation-warning">${label}</p><ul>${events.map(e=>`<li>${escapeHTML(e.title)} · ${escapeHTML(e.start_date)} ~ ${escapeHTML(e.end_date)}</li>`).join('')}</ul>`:'';
  const comparison=plan.comparison_status==='no_calendar'?'등록 일정이 없어 충돌 비교를 하지 못했습니다.':
    item.schedule_status!=='available'?'공식 날짜가 확인되지 않아 직접 충돌 여부는 판단할 수 없습니다.':
    !plan.direct_conflicts.length?'확인된 날짜와 등록 일정 사이의 직접 겹침은 없습니다. 일정이 변경되거나 미등록 일정이 있을 수 있어요.':'';
  return `<article class="card recommendation-card"><span class="tag">${item.kind==='cert'?'자격증':'공모전'}</span><h3>${escapeHTML(item.title)}</h3><p class="recommendation-copy">${escapeHTML(item.reason)}</p>
    <div class="recommendation-facts"><span>준비기간 <strong>약 ${item.preparation_days}일</strong></span><small>AI 추정 · 학습 경험과 하루 공부시간에 따라 달라집니다.</small>
    <p>${item.kind==='comp'?'접수 마감':'참고할 시험 시작일'}: <strong>${escapeHTML(item.action_date||'미확인')}</strong></p>
    ${item.kind==='cert'?'<p class="small-muted">접수 가능 여부와 응시 조건은 공식 상세정보에서 확인해 주세요.</p>':''}
    ${item.schedule_status==='registration_closed'?'<p class="recommendation-warning">조회된 시험은 접수가 마감되었습니다. 다음 접수 일정을 확인해 주세요.</p>':item.schedule_status!=='available'?'<p class="recommendation-warning">공식 일정이 없거나 조회에 실패했습니다. 날짜를 추정하지 않습니다.</p>':''}
    ${plan.time_is_short?'<p class="recommendation-warning">남은 기간이 AI 예상 준비기간보다 짧습니다.</p>':''}
    ${plan.exceeds_user_period?'<p class="recommendation-warning">AI 예상 준비기간이 대화에서 말한 준비 가능 기간보다 깁니다.</p>':''}
    ${comparison?`<p class="small-muted">${comparison}</p>`:''}
    ${conflictList(plan.direct_conflicts,'시험일·마감일과 겹치는 내 일정')}${conflictList(plan.preparation_conflicts,'예상 준비기간에 포함된 내 일정')}</div>
    <details class="detail-fold"><summary>준비 계획·참가 조건</summary><p>예상 준비 구간: ${escapeHTML(plan.preparation_start)} ~ ${escapeHTML(plan.preparation_end)} (AI 추정 기준)</p><ol>${item.plan.map(step=>`<li>${escapeHTML(step)}</li>`).join('')}</ol><p>${escapeHTML(item.eligibility||'응시·참가자격 충족 여부는 미확인입니다. 원문 조건을 확인해 주세요.')}</p></details>
    <div class="row"><button class="btn small" data-recommendation-id="${escapeHTML(item.id)}" data-recommendation-action="detail">상세보기</button><button class="btn alt small" data-recommendation-id="${escapeHTML(item.id)}" data-recommendation-action="save">♡ 관심 저장</button><button class="btn line small" data-recommendation-id="${escapeHTML(item.id)}" data-recommendation-action="schedule">＋ 일정 추가</button></div></article>`;
}

$('chatMessages').addEventListener('click',event=>{
  const button=event.target.closest('[data-recommendation-action]');if(!button)return;
  const id=button.dataset.recommendationId;
  if(!catalog.some(x=>x.id===id))return;
  if(button.dataset.recommendationAction==='detail')openDetail(id,'ai');
  if(button.dataset.recommendationAction==='save') {toggleBookmark(id);button.textContent=data.bookmarks.includes(id)?'♥ 저장됨':'♡ 관심 저장';}
  if(button.dataset.recommendationAction==='schedule')openEvent(id);
});

runRecommendation=async function () {
  if(recommendationBusy)return;
  const question=$('aiQuestion').value.trim();if(!question){toast('추천받을 내용을 입력해 주세요.');return;}
  if(!academicToken){toast('먼저 로그인해 주세요.');navigate('profile');return;}
  if(recommendationOwner!==academicToken)clearRecommendationChat();
  const owner=academicToken;
  recommendationBusy=true;sendRecommendationButton.disabled=true;$('aiQuestion').disabled=true;
  const messages=$('chatMessages');
  messages.querySelector('.chat-suggestions')?.remove();
  $('aiQuestion').placeholder='';
  messages.insertAdjacentHTML('beforeend',`<div class="bubble user">${escapeHTML(question)}</div><div class="bubble ai" id="recommendationLoading" role="status">프로필·공모전·공식 시험일정과 내 일정을 확인하고 있어요. 잠시 기다려 주세요.</div>`);
  $('aiQuestion').value='';messages.scrollTop=messages.scrollHeight;
  try {
    const localEvents=data.events.filter(e=>/^\d{4}-\d{2}-\d{2}$/.test(e.date)).slice(0,100).map(e=>({title:e.title,start_date:e.date,end_date:e.endDate||e.date}));
    const result=await academicRequest('/api/ai/recommend',{question,history:recommendationHistory.slice(-8),personal_events:localEvents,conversation_id:recommendationConversation});
    if(owner!==academicToken)return;
    recommendationConversation=result.conversation_id||null;
    $('recommendationLoading')?.remove();
    messages.insertAdjacentHTML('beforeend',`<div class="chat-answer">${renderConversationConditions(result.active_conditions)}<div class="bubble ai recommendation-copy">${escapeHTML(result.answer)}</div>${result.action==='clarify'?'<p class="small-muted">답해 주면 이 조건을 이어서 반영할게요.</p>':''}${result.warnings.map(w=>`<p class="recommendation-warning" role="status">${escapeHTML(w)}</p>`).join('')}${(result.assumptions||[]).length?`<details class="detail-fold"><summary>가정·확인이 필요한 정보</summary><ul>${result.assumptions.map(item=>`<li>${escapeHTML(item)}</li>`).join('')}</ul></details>`:''}${result.recommendations.map(renderRecommendationCard).join('')}<p class="small-muted">${escapeHTML(result.as_of)} 조회 기준 · 원문 정보는 변경될 수 있습니다.</p></div>`);
    recommendationHistory.push({role:'user',content:question},{role:'assistant',content:(result.answer+'\n'+result.recommendations.map(x=>x.title+': '+x.reason).join('\n')).slice(0,4000)});
    recommendationHistory=recommendationHistory.slice(-8);
  } catch(error) {
    $('recommendationLoading')?.remove();
    if(owner===academicToken){messages.insertAdjacentHTML('beforeend',`<div class="notice error" role="alert">${escapeHTML(error.message)} 질문을 입력창에 복원했습니다.</div>`);$('aiQuestion').value=question;}
  } finally {
    recommendationBusy=false;sendRecommendationButton.disabled=false;$('aiQuestion').disabled=false;messages.scrollTop=messages.scrollHeight;
    if(owner!==academicToken)clearRecommendationChat();
  }
};

// Clear conversation text immediately when changing accounts, including in-flight requests.
const previousRecommendationLogout=logoutAcademicAccount;
logoutAcademicAccount=function () {previousRecommendationLogout();recommendationHistory=[];recommendationConversation=null;recommendationOwner='';$('chatMessages').innerHTML=chatIntro;$('aiQuestion').placeholder=initialQuestionPlaceholder;};

function renderConversationConditions(conditions) {
  if(!conditions)return '';
  const parts=[];
  if(conditions.daily_study_hours!=null) parts.push('하루 '+conditions.daily_study_hours+'시간');
  if(conditions.max_preparation_days) parts.push('준비 가능 '+conditions.max_preparation_days+'일');
  if(conditions.experience_level) parts.push(({beginner:'처음 준비',intermediate:'기초 경험 있음',advanced:'경험 많음'})[conditions.experience_level]);
  if(conditions.participation) parts.push(conditions.participation==='solo'?'혼자 참가':'팀 참가');
  if(conditions.goal) parts.push(conditions.goal);
  return parts.length?`<p class="conversation-conditions">이번 대화 조건 · ${parts.map(escapeHTML).join(' · ')}<small>대화에서 바꾼 조건은 프로필 원본에 저장하지 않습니다.</small></p>`:'';
}
