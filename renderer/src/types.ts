export type ComponentId = 'title'|'network'|'dns'|'api'|'neural'|'tokens'|'attention'|'code'|'terminal'|'git'|'stack'|'pipeline'|'cluster'|'database'|'cache'|'timeline'|'bar'|'line'|'donut'|'comparison'|'hardware'|'architecture'|'flowchart'|'document';
export type VisualProps = {title:string;labels:string[];values:number[];code:string;note:string};
export type Visual = {component:ComponentId;props:VisualProps};
export type EvidenceImage={asset:string;title:string;source_url:string;source_title:string;license:string;license_url:string;author:string;caption:string;reference_url:string;reference_excerpt:string;claim_status:'reference_only'|'verbatim_source'};
export type Scene = {id:string;start_frame:number;end_frame:number;narration:string;purpose:string;visual:Visual;overlays:Visual[];camera:'push_in'|'orbit'|'pan'|'static';transition:'cut'|'fade'|'slide'|'wipe'|'zoom';source_ids:string[];evidence?:EvidenceImage[]};
export type Caption = {text:string;startMs:number;endMs:number;timestampMs:number|null;confidence:number|null;approximate:boolean;words:{text:string;start:number;end:number;confidence:number}[]};
export type Storyboard = {schema_version:1;project_id:string;title:string;language:string;theme:string;seed:number;fps:number;duration_frames:number;scenes:Scene[];captions:Caption[];warnings:string[]};
export type VideoProps = {storyboard:Storyboard;portrait:boolean;safeBottom:number;captionsEnabled:boolean};
