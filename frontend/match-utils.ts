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
