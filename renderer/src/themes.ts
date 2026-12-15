export const themes:Record<string,{bg:string;panel:string;text:string;muted:string;accent:string;secondary:string}> = {
 'cinematic-tech':{bg:'#080D16',panel:'#142033',text:'#F1F5F9',muted:'#94A3B8',accent:'#00D9FF',secondary:'#F5BB45'},
 minimal:{bg:'#101214',panel:'#24272c',text:'#ffffff',muted:'#aeb4bc',accent:'#ededed',secondary:'#93a8c4'},
 futuristic:{bg:'#09081a',panel:'#21163c',text:'#faf5ff',muted:'#b4a3ce',accent:'#b192ff',secondary:'#00D9FF'},
 educational:{bg:'#101b28',panel:'#23354c',text:'#f6f8fc',muted:'#adbed3',accent:'#79e5b5',secondary:'#ffd16c'},
 warm:{bg:'#1a120f',panel:'#34251e',text:'#fff6e8',muted:'#bea99a',accent:'#f5bb45',secondary:'#df8a62'},
 light:{bg:'#edf2f6',panel:'#ffffff',text:'#11243c',muted:'#52687d',accent:'#007b99',secondary:'#ad6400'},
};
export type Theme = typeof themes[string];
export const seeded = (seed:number,index:number) => {const v=Math.sin(seed*12.9898+index*78.233)*43758.5453;return v-Math.floor(v)};
