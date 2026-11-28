"""Live DB/RLS recommendation check. Test identities and schedules are always rolled back."""
import json
from contextlib import contextmanager
from uuid import uuid4
from unittest.mock import patch
from src.db.connection import connect
from src.web.auth import AuthUser
from src.recommendation import routes,service
from src.academic import routes as accounts


def main():
    conn=connect()
    @contextmanager
    def system():
        with conn.transaction():yield conn
    @contextmanager
    def personal(claims):
        with conn.transaction():
            conn.execute("select set_config('request.jwt.claims',%s,true),set_config('request.jwt.claim.sub',%s,true)",(json.dumps(claims),claims['sub']))
            conn.execute('set local role authenticated')
            try:yield conn
            finally:
                if conn.info.transaction_status.name!='INERROR':conn.execute('reset role')
    try:
        conn.execute('select 1');users=[]
        for _ in range(2):
            uid=str(uuid4());conn.execute("""insert into auth.users(id,instance_id,aud,role,email,raw_user_meta_data,raw_app_meta_data,created_at,updated_at)
                values(%s,'00000000-0000-0000-0000-000000000000','authenticated','authenticated',%s,'{}','{}',now(),now())""",(uid,uid+'@test.invalid'))
            users.append(AuthUser(uid,{'sub':uid,'role':'authenticated','aud':'authenticated'}))
            conn.execute("insert into public.calendar_events(user_id,title,event_type,start_date,end_date) values(%s,%s,'school',current_date,current_date+60)",(uid,'Owner A' if len(users)==1 else 'Owner B private'))
        contexts=[]
        def ai(name,schema,context):
            contexts.append(context)
            if name=='choose_candidates':return {'ids':[context['candidates'][0]['id']]}
            return {'answer':'DB-grounded test','recommendations':[{'id':context['verified_candidates'][0]['id'],'reason':'Verified data','preparation_days':20,'plan':[]}]}
        with patch.object(routes,'service_transaction',system),patch.object(routes,'user_transaction',personal),patch.object(accounts,'user_transaction',personal),patch.object(service,'gemini_json',side_effect=ai):
            accounts.save_account_profile(accounts.SchoolRequest(school='Test School',major='AI Software',year=2026,study='3시간 이상',period='최대'),users[0])
            result=routes.ai_recommend(routes.RecommendationRequest(question='AI contest recommendation',target='comp'),users[0])
            assert result['recommendations']
            assert contexts[0]['profile']['major']=='AI Software'
            assert float(contexts[0]['preferences']['daily_study_hours'])==3
            assert contexts[0]['preferences']['study_period_basis']=='max'
            assert any(x['title']=='Owner A' for x in contexts[0]['calendar'])
            assert not any(x['title']=='Owner B private' for x in contexts[0]['calendar'])
            assert result['recommendations'][0]['id'].startswith('contest-')
        print('PASS: real contests, saved study preferences, RLS-isolated user context, canonical recommendation IDs')
    finally:
        conn.rollback();conn.close();print('All test users and calendars rolled back.')


if __name__=='__main__':main()
