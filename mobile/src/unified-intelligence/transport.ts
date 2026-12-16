import { Platform } from 'react-native';
import { getAuthToken } from '@api/auth';
import { BASE, type Json, type Transport, PilotError, httpsOrigin, pathAllowed } from './contract';
/** Separate native-only transport: never enters the legacy retry or offline queue. */
export const nativeTransport:Transport=async(path,method,body,signal)=>{
  if(Platform.OS==='web'||!pathAllowed(path,method))throw new PilotError(403);
  const origin=httpsOrigin(process.env.EXPO_PUBLIC_API_URL||'');
  const token=await getAuthToken(); if(!token||token.length>16384||!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token))throw new PilotError(401);
  if(signal.aborted)throw new PilotError(503);
  const url=origin+BASE+path;
  const r=await fetch(url,{method,signal,redirect:'error',cache:'no-store',headers:{Authorization:`Bearer ${token}`,'Content-Type':'application/json','Cache-Control':'no-store'},body:body===undefined?undefined:JSON.stringify(body)});
  if(r.redirected||(r.url&&r.url!==url))throw new PilotError(502);
  if(!r.ok)throw new PilotError(r.status);
  if(!r.headers.get('content-type')?.includes('application/json'))throw new PilotError(502);
  const text=await r.text();if(text.length>524288)throw new PilotError(502);
  return JSON.parse(text) as Json;
};
