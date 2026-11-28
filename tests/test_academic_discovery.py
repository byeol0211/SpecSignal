import copy
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from src.academic.discovery import DiscoveryError, discover, validate_candidates, fetch_official_page, official_url

URL = 'https://www.dongyang.ac.kr/calendar'
EVENT = {'title':'중간고사','event_type':'MIDTERM','semester':'1','start_date':'2026-03-02',
         'end_date':'2026-03-02','source_url':URL,'evidence':'2026년 3월 2일 중간고사입니다.'}
DOCUMENT = {'school_name':'동양미래대학교','academic_year':2026,'scope':'undergraduate_common','events':[EVENT]}


class AcademicValidationTests(unittest.TestCase):
    def test_non_exam_events_excluded(self):
        doc=copy.deepcopy(DOCUMENT)
        doc['events'] += [dict(EVENT, title='기말고사',event_type='FINAL'),
                          dict(EVENT,title='개강',event_type='SEMESTER_START'),
                          dict(EVENT,title='방학',event_type='VACATION')]
        result=validate_candidates(doc,'동양미래대학교',2026,{URL})
        self.assertEqual([e['event_type'] for e in result],['MIDTERM','FINAL'])

    def test_cache_uses_same_filtered_indices_for_display_and_import(self):
        from src.academic.discovery import exam_candidates
        from src.academic.routes import public_job
        row={'id':'test','school_name':'동양미래대학교','campus':'','academic_year':2026,
             'status':'ready','message':None,'candidates':[dict(EVENT,event_type='VACATION'),EVENT]}
        self.assertEqual(public_job(row)['events'],[EVENT])
        self.assertEqual(exam_candidates(row['candidates'])[0],EVENT)

    def test_exact_school_year_and_date(self):
        result=validate_candidates(DOCUMENT,'동양미래대학교',2026,{URL})
        self.assertEqual(result[0]['start_date'],'2026-03-02')
        for key,value in [('school_name','다른대학교'),('academic_year',2025),('scope','department')]:
            document=copy.deepcopy(DOCUMENT);document[key]=value
            with self.subTest(key=key),self.assertRaises(DiscoveryError):
                validate_candidates(document,'동양미래대학교',2026,{URL})

    def test_invented_urls_invalid_dates_and_types_rejected(self):
        for key,value in [('source_url','https://fake.ac.kr/schedule'),('end_date','2026-02-01'),('start_date','2026-02-30'),('event_type','UNKNOWN')]:
            document=copy.deepcopy(DOCUMENT);document['events'][0][key]=value
            with self.subTest(key=key),self.assertRaises(DiscoveryError):
                validate_candidates(document,'동양미래대학교',2026,{URL})

    def test_duplicate_events_deduplicated(self):
        doc=copy.deepcopy(DOCUMENT);doc['events']*=2
        self.assertEqual(len(validate_candidates(doc,'동양미래대학교',2026,{URL})),1)

    def test_private_or_nonofficial_urls_rejected(self):
        for url in ['http://school.ac.kr','https://school.ac.kr.evil.com','https://user:pass@school.ac.kr','https://localhost','https://school.ac.kr:8080']:
            self.assertFalse(official_url(url))

    def test_campus_mismatch_rejected(self):
        document=copy.deepcopy(DOCUMENT);document['campus']='다른캠퍼스'
        with self.assertRaises(DiscoveryError):
            validate_candidates(document,'동양미래대학교',2026,{URL},'서울캠퍼스')

    def test_evidence_must_be_present_in_fetched_source(self):
        with patch('src.academic.discovery.search_sources',return_value=([URL],'')),patch('src.academic.discovery.fetch_official_page',return_value=(URL,DOCUMENT['school_name']+' 2026 '+EVENT['evidence'])),patch('src.academic.discovery.gemini_json',return_value=DOCUMENT):
            self.assertEqual(len(discover(DOCUMENT['school_name'],'',2026)),1)
        with patch('src.academic.discovery.search_sources',return_value=([URL],'')),patch('src.academic.discovery.fetch_official_page',return_value=(URL,DOCUMENT['school_name']+' 2026 different content')),patch('src.academic.discovery.gemini_json',return_value=DOCUMENT):
            with self.assertRaises(DiscoveryError):discover(DOCUMENT['school_name'],'',2026)

    def test_auth_error_is_safe(self):
        settings=SimpleNamespace(gemini_api_key='test-secret',gemini_model='test-model')
        with patch('src.academic.discovery.get_settings',return_value=settings),patch('src.academic.discovery.requests.post',return_value=SimpleNamespace(ok=False,status_code=401)):
            with self.assertRaises(DiscoveryError) as error:discover(DOCUMENT['school_name'],'',2026)
        self.assertNotIn('test-secret',str(error.exception))

    def test_private_address_rejected(self):
        from src.academic.discovery import public_target
        import socket
        with patch('src.academic.discovery.socket.getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',443))]):
            with self.assertRaises(DiscoveryError):public_target(URL)

    def test_search_requires_grounding_metadata(self):
        from src.academic.discovery import search_sources
        settings=SimpleNamespace(gemini_api_key='key',gemini_model='test')
        payload={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':URL}]}}]}
        with patch('src.academic.discovery.get_settings',return_value=settings),patch('src.academic.discovery.requests.post',return_value=SimpleNamespace(ok=True,json=lambda:payload)):
            with self.assertRaises(DiscoveryError):search_sources(DOCUMENT['school_name'],'',2026)

    def test_known_official_source_skips_search(self):
        with patch('src.academic.discovery.search_sources') as search,patch('src.academic.discovery.fetch_official_page',return_value=(URL,DOCUMENT['school_name']+' 2026 '+EVENT['evidence'])),patch('src.academic.discovery.gemini_json',return_value=DOCUMENT):
            self.assertEqual(len(discover(DOCUMENT['school_name'],'',2026,known_sources=[URL])),1)
        search.assert_not_called()

    def test_old_year_source_requires_new_search(self):
        with patch('src.academic.discovery.search_sources',return_value=([URL],'')) as search,patch('src.academic.discovery.fetch_official_page',side_effect=[(URL,DOCUMENT['school_name']+' 2025 calendar'),(URL,DOCUMENT['school_name']+' 2026 '+EVENT['evidence'])]),patch('src.academic.discovery.gemini_json',return_value=DOCUMENT):
            self.assertEqual(len(discover(DOCUMENT['school_name'],'',2026,known_sources=[URL])),1)
        search.assert_called_once()

    def test_search_quota_error_is_actionable(self):
        settings=SimpleNamespace(gemini_api_key='private',gemini_model='test')
        with patch('src.academic.discovery.get_settings',return_value=settings),patch('src.academic.discovery.requests.post',return_value=SimpleNamespace(ok=False,status_code=429)):
            with self.assertRaises(DiscoveryError) as error:discover(DOCUMENT['school_name'],'',2026)
        self.assertIn('Google Search',str(error.exception));self.assertNotIn('private',str(error.exception))

    def test_redirect_to_nonofficial_host_rejected(self):
        from src.academic.discovery import fetch_official_page
        import socket
        response=SimpleNamespace(status_code=302,headers={'Location':'https://evil.example/path'})
        from unittest.mock import MagicMock
        manager=MagicMock();manager.__enter__.return_value=response
        with patch('src.academic.discovery.socket.getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('1.1.1.1',443))]),patch('src.academic.discovery.requests.get',return_value=manager):
            with self.assertRaises(DiscoveryError):fetch_official_page(URL)

    def test_html_discards_scripts_and_preserves_evidence(self):
        from src.academic.discovery import PageText
        parser=PageText();parser.feed('<p>Official exam</p><script>fake date</script><p>2026-11-24</p>')
        text=' '.join(parser.parts)
        self.assertIn('Official exam',text);self.assertIn('2026-11-24',text);self.assertNotIn('fake',text)
