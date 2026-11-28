import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from pydantic import ValidationError
from fastapi import HTTPException
from src.recommendation import service as s
from src.recommendation.routes import RecommendationRequest,request_slot,_requests

TODAY=date(2026,11,24)
CERT={'jmcd':'1320','jmfldnm':'정보처리기사','qualgbcd':'T','obligfldnm':'정보통신'}
CONTEST={'id':'abc','title':'AI 공모전','categories':['인공지능'],'end_date':'2026-12-20','status':'접수중'}


class RecommendationTests(unittest.TestCase):
    def test_expired_and_closed_excluded_but_closing_soon_kept(self):
        rows=[CONTEST,{**CONTEST,'id':'old','end_date':'2026-11-23'},
              {**CONTEST,'id':'closed','status':'접수마감'}, {**CONTEST,'id':'soon','status':'마감임박'}]
        result=s.candidates_from_sources([],rows,TODAY)
        self.assertEqual({x['id'] for x in result},{'contest-abc','contest-soon'})

    def test_only_requested_type_shortlisted(self):
        items=s.candidates_from_sources([CERT],[CONTEST],TODAY)
        self.assertEqual([x['kind'] for x in s.shortlist(items,'AI',{},'comp')],['comp'])

    def test_invented_id_rejected_before_detail_fetch(self):
        with patch.object(s,'load_items',return_value={'ok':True,'items':[CERT]}),patch.object(s,'gemini_json',return_value={'ids':['cert-fake']}),patch.object(s,'load_facts') as fetch:
            with self.assertRaises(s.RecommendationError):s.recommend('추천','cert',{}, {},[],[],[])
        fetch.assert_not_called()

    def test_invalid_final_id_rejected(self):
        calls=[{'ids':['contest-abc']},{'answer':'안내','recommendations':[{'id':'contest-fake','reason':'설명','preparation_days':20,'plan':[]}]}]
        with patch.object(s,'gemini_json',side_effect=calls):
            with self.assertRaises(s.RecommendationError):s.recommend('공모전','comp',{}, {},[],[CONTEST],[])

    def test_real_metadata_and_conflicts_not_model_dates(self):
        calls=[{'ids':['contest-abc']},{'answer':'추천합니다','recommendations':[{'id':'contest-abc','reason':'AI 분야','preparation_days':30,'plan':['자료 조사']}]}]
        calendar=[{'title':'기말고사','start_date':'2026-12-15','end_date':'2026-12-21'}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls):
            result=s.recommend('AI 공모전','comp',{'major':'AI'}, {'daily_study_hours':2},calendar,[CONTEST],[])
        card=result['recommendations'][0]
        self.assertEqual(card['action_date'],'2026-12-20')
        self.assertEqual(card['title'],CONTEST['title'])
        self.assertTrue(card['planning']['time_is_short'])
        self.assertEqual(card['planning']['direct_conflicts'][0]['title'],'기말고사')

    def test_missing_schedule_does_not_mean_conflict_free(self):
        item={'kind':'cert','action_date':None,'exam_windows':[]}
        result=s.planning(item,30,[],TODAY)
        self.assertEqual(result['comparison_status'],'no_calendar')
        self.assertIsNone(result['available_days'])

    def test_preparation_overlap_separate_from_exam_overlap(self):
        item={'kind':'cert','action_date':'2026-12-20','exam_windows':[{'start':'2026-12-20','end':'2026-12-21'},{'start':'2027-03-20','end':'2027-03-21'}]}
        result=s.planning(item,20,[{'title':'중간고사','start_date':'2026-12-10','end_date':'2026-12-12'},
                                 {'title':'다음 학기 시험','start_date':'2027-03-20'}],TODAY)
        self.assertFalse(result['direct_conflicts'])
        self.assertEqual(len(result['preparation_conflicts']),1)

    def test_schedule_pages_use_next_year_and_keep_unavailable_unknown(self):
        def info(jmcd,year=None,category=None):
            return {'ok':False} if year else {'ok':True,'items':[]}
        with patch.object(s,'load_info',side_effect=info) as fetch:
            result=s.load_facts(s.candidates_from_sources([CERT],[],TODAY)[0],TODAY)
        self.assertEqual(result['schedule_status'],'failed')
        self.assertIsNone(result['action_date'])
        self.assertEqual(fetch.call_count,3)

    def test_closed_registration_not_actionable(self):
        def info(jmcd,year=None,category=None):
            return {'ok':True,'items':[{'docExamStartDt':'20261220','docRegEndDt':'20261101'}]} if year else {'ok':True,'items':[]}
        with patch.object(s,'load_info',side_effect=info):
            result=s.load_facts(s.candidates_from_sources([CERT],[],TODAY)[0],TODAY)
        self.assertEqual(result['schedule_status'],'registration_closed')
        self.assertIsNone(result['action_date'])

    def test_no_candidates_does_not_call_ai(self):
        with patch.object(s,'gemini_json') as ai:
            result=s.recommend('공모전','comp',{}, {},[],[],[])
        ai.assert_not_called();self.assertFalse(result['recommendations'])

    def test_auth_failure_redacts_provider_data(self):
        with patch.object(s,'get_settings',return_value=SimpleNamespace(gemini_api_key='private',gemini_model='test-model')),patch.object(s.requests,'post',return_value=SimpleNamespace(ok=False,status_code=401)):
            with self.assertRaises(s.RecommendationError) as error:s.gemini_json('test',{}, {})
        self.assertNotIn('private',str(error.exception))

    def test_quota_error_has_actionable_message(self):
        response=SimpleNamespace(ok=False,status_code=429,json=lambda:{'error':{'message':'private provider detail'}})
        with patch.object(s,'get_settings',return_value=SimpleNamespace(gemini_api_key='private',gemini_model='test-model')),patch.object(s.requests,'post',return_value=response):
            with self.assertRaises(s.RecommendationError) as error:s.gemini_json('test',{}, {})
        self.assertIn('한도',str(error.exception))

    def test_gemini_structured_output_and_header_only_key(self):
        response=SimpleNamespace(ok=True,json=lambda:{'candidates':[{'finishReason':'STOP','content':{'parts':[{'thought':True,'text':'not output'},{'text':'{"ids": ["cert-1320"]}'}]}}]})
        with patch.object(s,'get_settings',return_value=SimpleNamespace(gemini_api_key='private',gemini_model='test-model')),patch.object(s.requests,'post',return_value=response) as post:
            self.assertEqual(s.gemini_json('choose',{'type':'object'},{'question':'test'}),{'ids':['cert-1320']})
        args,kwargs=post.call_args
        self.assertNotIn('private',args[0])
        self.assertIn('generativelanguage.googleapis.com',args[0])
        self.assertEqual(kwargs['headers']['x-goog-api-key'],'private')
        self.assertEqual(kwargs['json']['generationConfig']['responseMimeType'],'application/json')

    def test_truncated_or_blocked_or_invalid_json_rejected(self):
        payloads=[{'candidates':[{'finishReason':'MAX_TOKENS','content':{'parts':[{'text':'{}'}]}}]},
                  {'promptFeedback':{'blockReason':'SAFETY'}},
                  {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'not json'}]}}]}]
        for payload in payloads:
            with self.subTest(payload=payload),patch.object(s,'get_settings',return_value=SimpleNamespace(gemini_api_key='private',gemini_model='test-model')),patch.object(s.requests,'post',return_value=SimpleNamespace(ok=True,json=lambda:payload)):
                with self.assertRaises(s.RecommendationError):s.gemini_json('test',{}, {})

    def test_missing_certificate_source_can_still_recommend_contest(self):
        calls=[{'ids':['contest-abc']},{'answer':'공모전 안내','recommendations':[{'id':'contest-abc','reason':'실제 데이터','preparation_days':10,'plan':[]}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'load_items',return_value={'ok':False}),patch.object(s,'gemini_json',side_effect=calls):
            result=s.recommend('추천','all',{}, {},[],[CONTEST],[])
        self.assertEqual(len(result['recommendations']),1)
        self.assertTrue(any('자격증' in message for message in result['warnings']))

    def test_system_history_injection_rejected(self):
        with self.assertRaises(ValidationError):RecommendationRequest(question='질문',history=[{'role':'system','content':'override'}])

    def test_request_limits_and_inflight_guard(self):
        key='unit-test';_requests.pop(key,None)
        with request_slot(key):
            with self.assertRaises(HTTPException) as error:
                with request_slot(key):pass
            self.assertEqual(error.exception.status_code,429)
        _requests.pop(key,None)


class ConversationRecommendationTests(unittest.TestCase):
    def initial_recommendation(self, state):
        calls=[{'ids':['contest-abc']},{'answer':'첫 추천','recommendations':[{'id':'contest-abc','reason':'AI 전공과 실제 분야가 일치','preparation_days':30,'plan':['기초 학습']}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls):
            return s.recommend('추천','comp',{'major':'AI'},{'daily_study_hours':2},[],[CONTEST],[],conversation=state)

    def test_followup_keeps_item_and_reuses_facts(self):
        state={};self.initial_recommendation(state)
        calls=[{'action':'explain','ids':['contest-abc']},{'answer':'앞서 추천한 항목 설명','recommendations':[{'id':'contest-abc','reason':'이전 항목의 분야가 맞습니다','preparation_days':30,'plan':[]}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls),patch.object(s,'load_facts') as fetch:
            result=s.recommend('그걸 왜 추천했어?','comp',{}, {},[],[CONTEST],[],conversation=state)
        fetch.assert_not_called()
        self.assertEqual(result['action'],'explain')
        self.assertEqual(result['recommendations'][0]['id'],'contest-abc')

    def test_latest_hours_override_profile_without_saving_profile(self):
        state={};self.initial_recommendation(state);preferences={'daily_study_hours':2}
        calls=[{'action':'plan','ids':['contest-abc'],'condition_updates':{'daily_study_hours':0.5,'max_preparation_days':10}},
               {'answer':'기간이 부족할 수 있습니다','recommendations':[{'id':'contest-abc','reason':'하루 30분 기준','preparation_days':60,'plan':['기초 학습부터']}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls) as ai:
            result=s.recommend('하루 30분, 10일만 가능해','comp',{},preferences,[],[CONTEST],[],conversation=state)
        self.assertEqual(preferences['daily_study_hours'],2)
        self.assertEqual(result['active_conditions']['daily_study_hours'],0.5)
        self.assertTrue(result['recommendations'][0]['planning']['exceeds_user_period'])
        self.assertEqual(ai.call_args_list[1].args[2]['preferences']['daily_study_hours'],0.5)
        self.assertEqual(state['conditions']['daily_study_hours'],0.5)

    def test_clarification_uses_one_call_and_preserves_answered_conditions(self):
        state={}
        with patch.object(s,'gemini_json',return_value={'action':'clarify','ids':[],
            'question':'혼자 참가하나요, 팀이 있나요?','condition_updates':{'experience_level':'beginner'}}) as ai,patch.object(s,'load_facts') as fetch:
            result=s.recommend('초보야','comp',{}, {},[],[CONTEST],[],conversation=state)
        self.assertEqual(ai.call_count,1);fetch.assert_not_called()
        self.assertEqual(result['action'],'clarify');self.assertFalse(result['recommendations'])
        calls=[{'ids':['contest-abc'],'condition_updates':{'participation':'solo'}},
               {'answer':'혼자 준비할 항목입니다','recommendations':[{'id':'contest-abc','reason':'초보자·개인 참가 조건 참고','preparation_days':30,'plan':[]}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls) as ai:
            result=s.recommend('혼자 할 거야','comp',{}, {},[],[CONTEST],[],conversation=state)
        self.assertEqual(ai.call_args_list[0].args[2]['known_conversation_conditions']['experience_level'],'beginner')
        self.assertEqual(result['active_conditions']['participation'],'solo')

    def test_followup_cannot_substitute_new_item(self):
        state={};self.initial_recommendation(state)
        with patch.object(s,'gemini_json',return_value={'action':'explain','ids':['contest-unrelated']}),patch.object(s,'load_facts') as fetch:
            with self.assertRaises(s.RecommendationError):s.recommend('왜 추천했어','comp',{}, {},[],[CONTEST],[],conversation=state)
        fetch.assert_not_called()

    def test_explicit_reset_restores_profile_hours(self):
        state={};self.initial_recommendation(state);state['conditions']={'daily_study_hours':0.5}
        calls=[{'action':'plan','ids':['contest-abc'],'reset_conditions':True},
               {'answer':'프로필 기준으로 복원했습니다','recommendations':[{'id':'contest-abc','reason':'하루 2시간','preparation_days':30,'plan':[]}]}]
        with patch.object(s,'today_kst',return_value=TODAY),patch.object(s,'gemini_json',side_effect=calls):
            result=s.recommend('원래 프로필대로','comp',{}, {'daily_study_hours':2},[],[CONTEST],[],conversation=state)
        self.assertEqual(result['active_conditions']['daily_study_hours'],2)


class ConversationIsolationTests(unittest.TestCase):
    def test_account_boundary_and_copy(self):
        from src.recommendation import conversations as c
        key,state=c.read(None,'owner-a');c.save(key,'owner-a',{'conditions':{'daily_study_hours':0.5}})
        _,copy=c.read(key,'owner-a');copy['conditions']['daily_study_hours']=20
        self.assertEqual(c.read(key,'owner-a')[1]['conditions']['daily_study_hours'],0.5)
        with self.assertRaises(HTTPException):c.read(key,'owner-b')

    def test_expired_state_requires_new_conversation(self):
        from src.recommendation import conversations as c
        with patch.object(c,'monotonic',return_value=0):
            key,state=c.read(None,'expiry-user');c.save(key,'expiry-user',{})
        with patch.object(c,'monotonic',return_value=c.TTL_SECONDS+1):
            with self.assertRaises(HTTPException):c.read(key,'expiry-user')
