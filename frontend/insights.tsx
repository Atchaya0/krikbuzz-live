import {chaseWinChance, projectedScore} from './match-utils';

type Over = {over:number;runs:number;wickets:number};
type Board = {
  batting_team:string;bowling_team:string;target:number|null;runs:number;wickets:number;legal_balls:number;innings:number;
  overs_log?:Over[];previous_overs?:Over[];partnership?:{runs:number;balls:number};
};
type OverBall = {seq:number;outcome:string};

const BAR = 14, GAP = 6, HEIGHT = 96;

function OverChart({current,previous}:{current:Over[];previous:Over[]}) {
  const top = Math.max(12,...current.map(o=>o.runs),...previous.map(o=>o.runs));
  const scale = (runs:number)=>(runs/top)*HEIGHT;
  const x = (over:number)=>(over-1)*(BAR+GAP);
  const label = current.length
    ? 'Runs per over: '+current.map(o=>`over ${o.over}, ${o.runs} runs${o.wickets?`, ${o.wickets} wickets`:''}`).join('; ')
    : 'No overs bowled yet';
  return <svg className="over-chart" role="img" aria-label={label} viewBox={`0 0 ${20*(BAR+GAP)-GAP} ${HEIGHT+30}`}>
    {previous.map(o=><rect key={'p'+o.over} className="bar previous" x={x(o.over)} y={HEIGHT+12-scale(o.runs)} width={BAR} height={scale(o.runs)} rx="2"/>)}
    {current.map(o=><g key={o.over}>
      <rect className="bar" x={x(o.over)+3} y={HEIGHT+12-scale(o.runs)} width={BAR-6} height={scale(o.runs)} rx="2"><title>{`Over ${o.over}: ${o.runs} runs`}</title></rect>
      {Array.from({length:o.wickets},(_,i)=><circle key={i} className="fall" cx={x(o.over)+BAR/2} cy={HEIGHT+6-scale(o.runs)-i*7} r="3"/>)}
    </g>)}
    {[1,5,10,15,20].map(over=><text key={over} x={x(over)+BAR/2} y={HEIGHT+27} textAnchor="middle">{over}</text>)}
  </svg>;
}

export function Insights({board,thisOver,overNumber}:{board:Board;thisOver:OverBall[];overNumber:number}) {
  const chance = chaseWinChance(board);
  const stand = board.partnership;
  return <section className="panel insights" aria-label="Match insights">
    <h2>Match insights</h2>
    {chance===null
      ? <div className="stat-row"><div><small>PROJECTED SCORE</small><strong>{projectedScore(board)}</strong></div>{stand&&<div><small>PARTNERSHIP</small><strong>{stand.runs} <em>({stand.balls})</em></strong></div>}</div>
      : <><div className="win-labels"><span>{board.batting_team} <b>{chance}%</b></span><span><b>{100-chance}%</b> {board.bowling_team}</span></div>
          <div className="win-bar" role="meter" aria-label={`Estimated chance ${board.batting_team} win`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={chance}><span style={{width:chance+'%'}}/></div>
          {stand&&<div className="stat-row"><div><small>PARTNERSHIP</small><strong>{stand.runs} <em>({stand.balls})</em></strong></div></div>}</>}
    <p className="estimate-note">{chance===null?'Projection':'Win chance'} is a simple estimate from runs, balls and wickets left, not a betting or official figure.</p>
    {thisOver.length>0&&<div className="this-over"><small>OVER {overNumber}</small>{thisOver.map(b=><span key={b.seq} className={'ball '+(b.outcome==='W'?'wicket':b.outcome==='4'||b.outcome==='6'?'boundary':'')}>{b.outcome}</span>)}</div>}
    <h3>Runs per over{board.previous_overs?.length?<span className="legend">faded bars: first innings</span>:null}</h3>
    <OverChart current={board.overs_log||[]} previous={board.previous_overs||[]}/>
  </section>;
}
