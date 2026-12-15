import {useMemo} from 'react';
import {createHighlighterCoreSync} from 'shiki/core';
import {createJavaScriptRegexEngine} from 'shiki/engine/javascript';
import typescript from 'shiki/langs/typescript.mjs';
import githubDark from 'shiki/themes/github-dark.mjs';
const highlighter=createHighlighterCoreSync({themes:[githubDark],langs:[typescript],engine:createJavaScriptRegexEngine()});
const segmenter=new Intl.Segmenter('bn',{granularity:'grapheme'});
export function CodeLine({text,visible}:{text:string;visible:number}){const tokens=useMemo(()=>highlighter.codeToTokens(text,{lang:'typescript',theme:'github-dark'}).tokens[0]??[],[text]);let count=0;return <>{tokens.map((token,i)=>{const parts=Array.from(segmenter.segment(token.content),part=>part.segment);const allowed=Math.max(0,Math.min(parts.length,visible-count));count+=parts.length;return <span key={i} style={{color:token.color}}>{parts.slice(0,allowed).join('')}</span>})}</>}
