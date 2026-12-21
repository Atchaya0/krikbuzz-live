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
