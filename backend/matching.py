"""Sparse monotone anchors; bound ambiguous-region work and flag uncertainty."""
from bisect import bisect_left
from collections import Counter,defaultdict
from difflib import SequenceMatcher


def match_tokens(source:list[str],target:list[str]) -> tuple[dict[int,int],set[int]]:
    matches={};uncertain=set()
    left=0;right_s=len(source);right_t=len(target)
    while left<min(right_s,right_t) and source[left]==target[left]:
        matches[left]=left;left+=1
    while right_s>left and right_t>left and source[right_s-1]==target[right_t-1]:
        right_s-=1;right_t-=1;matches[right_s]=right_t
    a=Counter(source[left:right_s]);b=Counter(target[left:right_t])
    unique={word:i for i,word in enumerate(target[left:right_t],left) if b[word]==1}
    pairs=[(i,unique[word]) for i,word in enumerate(source[left:right_s],left) if a[word]==1 and word in unique]
    # Longest increasing subsequence of unique target positions, O(k log k).
    tails=[];tail_ids=[];previous=[]
    for i,(_,position) in enumerate(pairs):
        slot=bisect_left(tails,position);previous.append(tail_ids[slot-1] if slot else -1)
        if slot==len(tails):tails.append(position);tail_ids.append(i)
        else:tails[slot]=position;tail_ids[slot]=i
    anchors=[]
    cursor=tail_ids[-1] if tail_ids else -1
    while cursor>=0:anchors.append(pairs[cursor]);cursor=previous[cursor]
    anchors.reverse()
    boundaries=[(left-1,left-1),*anchors,(right_s,right_t)]
    for start,end in zip(boundaries,boundaries[1:]):
        sa,ta=start[0]+1,start[1]+1;sb,tb=end
        if sa<sb and ta<tb:
            if (sb-sa)*(tb-ta)<=65536:
                for block in SequenceMatcher(None,source[sa:sb],target[ta:tb],autojunk=False).get_matching_blocks():
                    for offset in range(block.size):matches[sa+block.a+offset]=ta+block.b+offset
            else:
                # No quadratic global diff on repetitive long regions. Occurrence
                # lists plus bisection use linear storage; these matches stay approximate.
                positions=defaultdict(list)
                for j in range(ta,tb):positions[target[j]].append(j)
                next_position=ta
                for i in range(sa,sb):
                    choices=positions.get(source[i],[]);slot=bisect_left(choices,next_position)
                    if slot<len(choices) and choices[slot]-next_position<=256:
                        matches[i]=choices[slot];next_position=choices[slot]+1
                uncertain.update(range(sa,sb))
        if end[0]<right_s:matches[end[0]]=end[1]
    return matches,uncertain
