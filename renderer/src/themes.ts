import palettes from '../contracts/themes.json';
export const themes:Record<string,{bg:string;panel:string;text:string;muted:string;accent:string;secondary:string}> = palettes;
export type Theme = typeof themes[string];
export const seeded = (seed:number,index:number) => {const v=Math.sin(seed*12.9898+index*78.233)*43758.5453;return v-Math.floor(v)};
