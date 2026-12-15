/** Ordered, non-overlapping captions: O(log n) lookup, O(1) extra space. */
export function captionAt<T extends {startMs:number;endMs:number}>(items:readonly T[],time:number):T|undefined{
 let low=0,high=items.length;
 while(low<high){const middle=(low+high)>>>1;if(items[middle].startMs<=time)low=middle+1;else high=middle}
 const item=items[low-1];return item&&time<item.endMs?item:undefined;
}
