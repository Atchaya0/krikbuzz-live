export type MatchTiming = {legal_balls:number;over_started:boolean};
export type ChatItem = {id:number};

export function nextPredictionOver(board:MatchTiming|null):number {
  return board ? Math.floor(board.legal_balls/6)+1+Number(board.over_started) : 1;
}

export function sequenceDisposition(last:number, incoming:number):'duplicate'|'next'|'gap' {
  if (incoming<=last) return 'duplicate';
  return incoming===last+1?'next':'gap';
}

export function mergeChat<T extends ChatItem>(existing:T[], incoming:T[]):T[] {
  return Array.from(new Map([...existing,...incoming].map(message=>[message.id,message])).values())
    .sort((a,b)=>a.id-b.id).slice(-100);
}

export type ChaseState = {target:number|null;runs:number;wickets:number;legal_balls:number};

// The simulator scores about 1.46 runs per legal ball and loses a wicket about every 19.4 balls.
const RUNS_PER_BALL = 1.46;
const BALLS_PER_WICKET = 19.4;

function usableBalls(state:ChaseState):number {
  return Math.min(120-state.legal_balls, (10-state.wickets)*BALLS_PER_WICKET);
}

export function projectedScore(state:ChaseState):number {
  return Math.round(state.runs+usableBalls(state)*RUNS_PER_BALL);
}

/** Estimated chance (1-99, or 0/100 once decided) that the chasing side wins; null in the first innings. */
export function chaseWinChance(state:ChaseState):number|null {
  if (state.target===null) return null;
  const needed=state.target-state.runs;
  if (needed<=0) return 100;
  if (state.legal_balls>=120||state.wickets>=10) return 0;
  const margin=usableBalls(state)*RUNS_PER_BALL-needed;
  const spread=Math.sqrt(usableBalls(state))+1.5;
  return Math.min(99,Math.max(1,Math.round(100/(1+Math.exp(-margin/spread)))));
}
