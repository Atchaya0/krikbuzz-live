import {test,expect} from '@playwright/test';
import {mkdirSync} from 'node:fs';

test('responsive live views, navigation, auth, prediction, ask and reconnection',async ({page,context})=>{
  const errors:string[]=[];
  page.on('pageerror',error=>errors.push(error.message));
  mkdirSync('test-results/screenshots',{recursive:true});
  await page.goto('/');
  await expect(page.locator('.connection')).toContainText('Live');
  await expect(page.locator('.score')).toBeVisible({timeout:15000});
  for(const width of [320,390,768,1440]){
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
  await page.getByRole('button',{name:'Ask the match',exact:true}).click();
  await page.getByRole('textbox',{name:'Question'}).fill('What is the current run rate?');
  await page.getByRole('button',{name:'Ask',exact:true}).click();
  await expect(page.getByRole('status')).toContainText('Current run rate');
  await context.setOffline(true);
  await expect(page.locator('.connection')).toContainText(/Offline|Reconnecting|Connecting/,{timeout:25000});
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
