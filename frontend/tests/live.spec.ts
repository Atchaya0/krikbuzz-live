import {test,expect} from '@playwright/test';
import {mkdirSync} from 'node:fs';

test('responsive live views, navigation, auth, prediction, ask and reconnection',async ({page,context})=>{
  const errors:string[]=[];
  page.on('pageerror',error=>errors.push(error.message));
  mkdirSync('test-results/screenshots',{recursive:true});
  await page.goto('/');
  await expect(page.locator('.connection')).toContainText('Live');
  await expect(page.locator('.score')).toBeVisible({timeout:15000});
  for(const width of [320,360,390,768,1024,1440]){
    await page.setViewportSize({width,height:900});
    await expect(page.locator('.hero')).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
    await page.screenshot({path:'test-results/screenshots/live-'+width+'.png',fullPage:true});
  }
  await page.getByRole('button',{name:'Sign in'}).click();
  await page.getByRole('button',{name:'New here? Create account'}).click();
  const unique=Date.now();
  await page.getByRole('textbox',{name:'Name'}).fill('Browser Fan');
  await page.getByRole('textbox',{name:'Email'}).fill('browser'+unique+'@example.com');
  await page.getByLabel('Password').fill('SecurePassword1234');
  await page.getByRole('button',{name:'Sign up'}).click();
  await expect(page.getByRole('button',{name:'Sign out'})).toBeVisible();
  await page.getByRole('button',{name:'6-10 RUNS'}).click();
  await expect(page.getByText('Prediction submitted')).toBeVisible();
  await page.getByRole('button',{name:'Scorecard'}).click();
  await expect(page.getByRole('heading',{name:'Bowling'})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Innings highlights'})).toBeVisible();
  await page.getByRole('button',{name:'Ask the match',exact:true}).click();
  await page.getByRole('textbox',{name:'Question'}).fill('What is the current run rate?');
  await page.getByRole('button',{name:'Ask',exact:true}).click();
  await expect(page.getByRole('status').filter({hasText:'Current run rate'})).toBeVisible();
  await page.evaluate(async()=>{await navigator.serviceWorker.ready});
  await expect.poll(()=>page.evaluate(()=>Boolean(navigator.serviceWorker.controller))).toBe(true);
  await expect.poll(()=>page.evaluate(()=>Object.keys(localStorage).some(key=>key.startsWith('krikbuzz-score-v1:')))).toBe(true);
  const shell=await page.evaluate(async()=>{
    const cache=await caches.open('krikbuzz-shell-v2');
    return (await cache.keys()).map(request=>new URL(request.url).pathname);
  });
  expect(shell.some(path=>path.endsWith('.js')&&path.startsWith('/assets/'))).toBeTruthy();
  await context.setOffline(true);
  await expect(page.locator('.connection')).toContainText(/Offline|Reconnecting|Connecting/,{timeout:25000});
  await page.goto('/?offline=1',{waitUntil:'domcontentloaded'});
  await expect(page.locator('.score')).toBeVisible();
  await expect(page.locator('.sync-status')).toContainText('Cached score');
  await expect(page.locator('.live-tag')).toContainText('STALE');
  await context.setOffline(false);
  await expect(page.locator('.connection')).toContainText('Live',{timeout:25000});
  await page.getByRole('button',{name:'Sign out'}).click();
  await page.getByRole('button',{name:'Sign in'}).click();
  await page.getByRole('textbox',{name:'Email'}).fill('browser'+unique+'@example.com');
  await page.getByLabel('Password').fill('SecurePassword1234');
  await page.getByRole('dialog').getByRole('button',{name:'Sign in',exact:true}).click();
  await expect(page.getByRole('button',{name:'Sign out'})).toBeVisible();
  expect(errors).toEqual([]);
});

test('real moderated fan chat crosses independent browser sessions',async ({browser})=>{
  test.skip(process.env.RUN_LIVE_AI!=='1','Requires configured real AI provider and explicit RUN_LIVE_AI=1');
  const contexts=await Promise.all([browser.newContext(),browser.newContext()]);
  try{
    const pages=await Promise.all(contexts.map(c=>c.newPage()));
    for(const [i,page] of pages.entries()){
      await page.goto('http://localhost:5173');
      await page.getByRole('button',{name:'Sign in'}).click();
      await page.getByRole('button',{name:'New here? Create account'}).click();
      await page.getByRole('textbox',{name:'Name'}).fill('Chat Fan '+i);
      await page.getByRole('textbox',{name:'Email'}).fill('chat'+Date.now()+i+'@example.com');
      await page.getByLabel('Password').fill('SecurePassword1234');
      await page.getByRole('button',{name:'Sign up'}).click();
      await expect(page.getByRole('button',{name:'Sign out'})).toBeVisible();
      await page.getByRole('button',{name:'Fan chat',exact:true}).click();
    }
    const message='Brilliant straight drive! '+Date.now();
    await pages[0].getByRole('textbox',{name:'Chat message'}).fill(message);
    await pages[0].locator('form button').click();
    await expect(pages[1].getByText(message,{exact:true})).toBeVisible({timeout:15000});
  }finally{
    await Promise.all(contexts.map(context=>context.close()));
  }
});

test('voice controls and text fallback with browser API fixture',async ({page})=>{
  await page.addInitScript(()=>{
    class RecognitionFixture {
      lang='';
      interimResults=false;
      onresult:((event:any)=>void)|null=null;
      onerror:((event:any)=>void)|null=null;
      onend:(()=>void)|null=null;
      start(){
        this.onresult?.({results:[[{transcript:'What is the current run rate?'}]]});
        setTimeout(()=>this.onend?.(),20);
      }
      abort(){this.onend?.()}
    }
    Object.defineProperty(window,'SpeechRecognition',{value:RecognitionFixture,configurable:true});
  });
  await page.goto('/');
  await expect(page.locator('.score')).toBeVisible({timeout:15000});
  await page.getByRole('button',{name:'Ask the match',exact:true}).click();
  await page.getByRole('button',{name:'Start voice input'}).click();
  await expect(page.getByRole('textbox',{name:'Question'})).toHaveValue('What is the current run rate?');
  await page.getByRole('button',{name:'Ask',exact:true}).click();
  await expect(page.getByRole('status').filter({hasText:'Current run rate'})).toBeVisible();
  await page.getByRole('textbox',{name:'Question'}).fill('How many extras?');
  await page.getByRole('button',{name:'Ask',exact:true}).click();
  await expect(page.getByRole('status').filter({hasText:'extras'})).toBeVisible();
});


test('wicket alert subscription and service worker notification fixture',async ({page,context})=>{
  await page.addInitScript(()=>{
    let subscribed=false;
    const endpoint='https://fcm.googleapis.com/fcm/send/browser-fixture';
    const subscription={endpoint,toJSON:()=>({endpoint,keys:{p256dh:'fixture',auth:'fixture'}}),unsubscribe:async()=>{subscribed=false;return true}};
    Object.defineProperty(PushManager.prototype,'getSubscription',{value:async()=>subscribed?subscription:null,configurable:true});
    Object.defineProperty(PushManager.prototype,'subscribe',{value:async()=>{subscribed=true;return subscription},configurable:true});
    Object.defineProperty(Notification,'requestPermission',{value:async()=>'granted',configurable:true});
  });
  const calls:string[]=[];
  await page.route('**/api/push/config',route=>route.fulfill({json:{public_key:'BA'}}));
  await page.route('**/api/push/subscribe',route=>{calls.push('subscribe');return route.fulfill({status:201,json:{subscribed:true}})});
  await page.route('**/api/push/unsubscribe',route=>{calls.push('unsubscribe');return route.fulfill({json:{subscribed:false}})});
  await page.goto('/');
  await page.evaluate(async()=>{await navigator.serviceWorker.ready});
  await expect(page.getByRole('heading',{name:'Wicket alerts'})).toBeVisible();
  await page.getByRole('button',{name:'Sign in'}).click();
  await page.getByRole('button',{name:'New here? Create account'}).click();
  await page.getByRole('textbox',{name:'Name'}).fill('Push Fixture Fan');
  await page.getByRole('textbox',{name:'Email'}).fill('push'+Date.now()+'@example.com');
  await page.getByLabel('Password').fill('SecurePassword1234');
  await page.getByRole('button',{name:'Sign up'}).click();
  await page.getByRole('button',{name:'Enable alerts'}).click();
  await expect(page.getByText('Wicket alerts enabled on this device.')).toBeVisible();
  await page.getByRole('button',{name:'Disable alerts'}).click();
  await expect(page.getByText('Wicket alerts disabled.')).toBeVisible();
  expect(calls).toEqual(['subscribe','unsubscribe']);
  const worker=context.serviceWorkers()[0];
  await worker.evaluate(async()=>{
    const sw=self as unknown as ServiceWorkerGlobalScope;
    const observed:unknown[]=[];
    Object.defineProperty(sw.registration,'showNotification',{value:async (...args:unknown[])=>{observed.push(args)},configurable:true});
    const data=JSON.stringify({title:'Wicket!',body:'Fixture wicket',tag:'wicket-1'});
    sw.dispatchEvent(new PushEvent('push',{data}));
    sw.dispatchEvent(new PushEvent('push',{data}));
    for(let i=0;i<40&&observed.length===0;i++) await new Promise(resolve=>setTimeout(resolve,50));
    await new Promise(resolve=>setTimeout(resolve,200));
    if(JSON.stringify(observed)!==JSON.stringify([['Wicket!',{body:'Fixture wicket',tag:'wicket-1',icon:'/icon-192.png',badge:'/icon-192.png'}]]))throw new Error('Expected service worker notification was not displayed');
  });
});
