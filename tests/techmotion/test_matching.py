from backend.matching import match_tokens
from backend.text import align

def test_insertions_and_omissions_keep_monotone_anchors():
    a='a browser asks DNS for an address and receives a reply'.split()
    b='a browser now asks DNS for address and receives a reply'.split()
    matches,uncertain=match_tokens(a,b)
    assert all(a[i]==b[j] for i,j in matches.items())
    ordered=[matches[i] for i in sorted(matches)]
    assert ordered==sorted(set(ordered))
    assert matches[3]==4 and 5 not in matches and not uncertain

def test_long_repetitive_region_is_bounded_and_marked_uncertain():
    a=['left']+['repeat']*20000+['end-a']
    b=['right']+['repeat']*20000+['end-b']
    matches,uncertain=match_tokens(a,b)
    assert len(matches)==20000
    assert uncertain
    assert all(a[i]==b[j] for i,j in matches.items())

def test_alignment_late_sentence_is_indexed_correctly():
    words=[{'text':w,'start':i*.2,'end':(i+1)*.2} for i,w in enumerate('one two three four five six'.split())]
    result=align('One two. Three four. Five six.',words,1.2)
    assert result['confidence']==1
    assert len(result['captions'])==3
    assert abs(result['captions'][2]['startMs']-800)<.01
