from backend.review import review,quantities

def test_contextual_quantity_mismatch_is_review_only():
    result=review('DNS servers listen on port 54.',[{'url':'https://example.com/dns','summary':'DNS servers listen on port 53.'}])
    claim=result['claims'][0]
    assert claim['status']=='possible_mismatch'
    assert claim['findings'][0]['narration']==['54.0']
    assert 'not factual verification' in result['notice']

def test_unrelated_numbers_do_not_become_contradictions():
    result=review('DNS servers listen on port 54.',[{'url':'https://example.com','summary':'A game server listens on port 53.'}])
    assert result['claims'][0]['status']=='no_reference'

def test_no_references_and_bengali_quantities_are_explicit():
    assert quantities('পোর্ট ৫৩ এবং ১০০ শতাংশ')=={'port':{'53.0'},'%':{'100.0'}}
    assert review('DNS resolves names.',[])['claims'][0]['status']=='no_reference'

def test_uncertain_captions_are_preserved_for_review():
    cap={'text':'Hello','startMs':0,'endMs':1000,'confidence':.2,'approximate':True}
    assert review('Hello',[],[cap])['uncertain_captions']==[cap]

def test_bengali_topic_reference_is_not_mislabeled_as_literal_evidence():
    result=review('DNS ঠিকানা খুঁজে বের করে।',[{'url':'https://www.rfc-editor.org/rfc/rfc1034.html','summary':'Domain names are a hierarchical naming system.'}])
    claim=result['claims'][0]
    assert claim['status']=='reference_found'
    assert claim['sources'][0]['match_basis']=='topic_reference'
    assert claim['findings']==[]
