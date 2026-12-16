import { NextRequest } from 'next/server';
import { pilotProxy } from '@/modules/unified-intelligence/proxy-core';
export const dynamic='force-dynamic';
export const runtime='nodejs';
type Ctx={params:Promise<{path:string[]}>};
async function proxy(request:NextRequest,ctx:Ctx){
  return pilotProxy(request,(await ctx.params).path,request.cookies.get('hsaai_access_token')?.value,{publicUrl:process.env.APP_PUBLIC_URL||'',gatewayUrl:process.env.API_GATEWAY_URL||'http://127.0.0.1:8000'});
}
export async function GET(request:NextRequest,ctx:Ctx){return proxy(request,ctx);}
export async function POST(request:NextRequest,ctx:Ctx){return proxy(request,ctx);}
