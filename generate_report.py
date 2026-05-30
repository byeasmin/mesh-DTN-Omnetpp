#!/usr/bin/env python3
"""
generate_report.py
==================
DTN-MeshNet Simulation Report Generator

Usage:
    python3 generate_report.py               # reads results/ folder
    python3 generate_report.py log.txt       # reads a pasted log file

Parses OMNeT++ finish() output and generates a self-contained HTML report
with interactive charts (Chart.js via CDN — no install needed).

Output: DTN_Report.html  (open in any browser)
"""

import sys, os, re, json, datetime

# ================================================================
#  PARSE
# ================================================================
def parse_log(text):
    """
    Extract per-node stats from OMNeT++ INFO lines.
    Returns dict: { nodeName: {generated, delivered, dropped,
                                stored, pdr, avgDelay, avgHops, battery} }
    """
    nodes = {}
    current = None

    for line in text.splitlines():
        line = line.strip()

        # New node block
        m = re.search(r'STATS:\s+(\S+)', line)
        if m:
            current = m.group(1)
            nodes[current] = {}
            continue

        if current is None:
            continue

        def grab(label, key, cast=float):
            pat = rf'{label}\s*:\s*([0-9.e+\-]+)'
            mm = re.search(pat, line)
            if mm:
                try:
                    nodes[current][key] = cast(mm.group(1))
                except:
                    pass

        grab('Generated',  'generated',  int)
        grab('Delivered',  'delivered',  int)
        grab('Dropped',    'dropped',    int)
        grab('Stored',     'stored',     int)
        grab('PDR',        'pdr',        float)
        grab('Avg Delay',  'avgDelay',   float)
        grab('Avg Hops',   'avgHops',    float)
        grab('Battery',    'battery',    float)

    return nodes

def load_sca_folder(folder):
    """Try to load .sca files from results folder."""
    import glob
    results = {}
    for f in glob.glob(os.path.join(folder,'**','*.sca'), recursive=True):
        with open(f) as fh:
            content = fh.read()
        # crude scalar extraction
        config = 'Unknown'
        cm = re.search(r'attr configname\s+"?(\w+)"?', content)
        if cm: config = cm.group(1)
        for mm in re.finditer(r'scalar\s+(\S+)\s+(\S+)\s+([\d.e+\-]+)', content):
            mod, name, val = mm.group(1), mm.group(2), float(mm.group(3))
            node = mod.split('.')[-1]
            key = f"{config}::{node}"
            if key not in results: results[key] = {'config': config, 'node': node}
            results[key][name] = val
    return results

# ================================================================
#  HTML TEMPLATE
# ================================================================
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DTN-MeshNet Simulation Report</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  :root {
    --bg: #0f1117;
    --card: #1a1d2e;
    --border: #2a2d3e;
    --accent1: #4f8ef7;
    --accent2: #f7914f;
    --accent3: #4ff7a0;
    --text: #e0e4f0;
    --muted: #8890a4;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text);
         font-family: 'Segoe UI', system-ui, sans-serif; }

  header {
    background: linear-gradient(135deg, #1a1d2e 0%, #0f1117 100%);
    border-bottom: 1px solid var(--border);
    padding: 32px 48px;
  }
  header h1 { font-size: 2rem; font-weight: 700;
    background: linear-gradient(90deg, #4f8ef7, #a78bfa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  header p  { color: var(--muted); margin-top: 6px; font-size: 0.9rem; }

  .container { max-width: 1200px; margin: 0 auto; padding: 32px 24px; }

  h2 { font-size: 1.2rem; color: var(--accent1); margin-bottom: 16px;
       border-left: 3px solid var(--accent1); padding-left: 12px; }

  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px;
            margin-bottom: 32px; }
  .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 24px;
            margin-bottom: 32px; }
  @media(max-width:768px){ .grid2,.grid3{ grid-template-columns:1fr; } }

  .card { background: var(--card); border: 1px solid var(--border);
          border-radius: 12px; padding: 20px; }

  .stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
               margin-bottom: 32px; }
  @media(max-width:600px){ .stat-grid{ grid-template-columns:repeat(2,1fr); } }

  .stat { background: var(--card); border: 1px solid var(--border);
          border-radius: 10px; padding: 16px; text-align: center; }
  .stat .val { font-size: 2rem; font-weight: 700; }
  .stat .lbl { font-size: 0.78rem; color: var(--muted); margin-top: 4px; }
  .stat.blue .val  { color: var(--accent1); }
  .stat.orange .val{ color: var(--accent2); }
  .stat.green .val { color: var(--accent3); }
  .stat.purple .val{ color: #a78bfa; }

  canvas { max-height: 320px; }

  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  th { background: #252840; color: var(--muted); font-weight: 600;
       padding: 10px 14px; text-align: left; }
  td { padding: 9px 14px; border-bottom: 1px solid var(--border); }
  tr:hover td { background: #1e2135; }
  .badge { display: inline-block; border-radius: 4px; padding: 2px 8px;
           font-size: 0.78rem; font-weight: 600; }
  .badge.hi  { background:#1a3a1a; color:#4ff7a0; }
  .badge.mid { background:#2a2a10; color:#f7d14f; }
  .badge.lo  { background:#3a1a1a; color:#f7714f; }

  footer { text-align: center; color: var(--muted); font-size: 0.8rem;
           padding: 32px; border-top: 1px solid var(--border); margin-top: 16px; }

  .section { margin-bottom: 40px; }

  .drone-path { stroke-dasharray: 6 3; animation: dash 20s linear infinite; }
  @keyframes dash { to { stroke-dashoffset: -200; } }
</style>
</head>
<body>

<header>
  <h1>🛸 DTN-MeshNet Simulation Report</h1>
  <p>Drone-Assisted Delay Tolerant Network &nbsp;|&nbsp;
     OMNeT++ Simulation &nbsp;|&nbsp;
     Generated: <span id="gentime"></span></p>
</header>

<div class="container">

  <!-- ── Summary Stats ── -->
  <div class="section">
    <h2>Network Overview</h2>
    <div class="stat-grid" id="statGrid"></div>
  </div>

  <!-- ── PDR Comparison ── -->
  <div class="section">
    <h2>Packet Delivery Ratio (PDR) — Algorithm Comparison</h2>
    <div class="grid2">
      <div class="card">
        <canvas id="pdrBar"></canvas>
      </div>
      <div class="card">
        <canvas id="pdrRadar"></canvas>
      </div>
    </div>
  </div>

  <!-- ── Delay & Hops ── -->
  <div class="section">
    <h2>Average End-to-End Delay &amp; Hop Count</h2>
    <div class="grid2">
      <div class="card"><canvas id="delayChart"></canvas></div>
      <div class="card"><canvas id="hopChart"></canvas></div>
    </div>
  </div>

  <!-- ── Per-Node PDR ── -->
  <div class="section">
    <h2>Per-Node PDR — All Algorithms</h2>
    <div class="card">
      <canvas id="nodeChart" style="max-height:380px"></canvas>
    </div>
  </div>

  <!-- ── Battery ── -->
  <div class="section">
    <h2>Battery Consumption</h2>
    <div class="card">
      <canvas id="battChart" style="max-height:280px"></canvas>
    </div>
  </div>

  <!-- ── Drone Activity ── -->
  <div class="section">
    <h2>Drone Performance</h2>
    <div class="grid2">
      <div class="card"><canvas id="droneBar"></canvas></div>
      <div class="card" id="droneMap">
        <svg viewBox="0 0 600 400" style="width:100%;border-radius:8px;background:#0f1117">
          <!-- Grid -->
          <defs>
            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e2135" stroke-width="1"/>
            </pattern>
          </defs>
          <rect width="600" height="400" fill="url(#grid)"/>
          <!-- Static nodes -->
          <g id="staticNodes"></g>
          <!-- Drone paths (animated) -->
          <g id="dronePaths"></g>
        </svg>
        <p style="text-align:center;color:var(--muted);font-size:0.78rem;margin-top:8px">
          Network topology with drone coverage areas</p>
      </div>
    </div>
  </div>

  <!-- ── Detailed Table ── -->
  <div class="section">
    <h2>Detailed Node Statistics</h2>
    <div class="card" style="overflow-x:auto">
      <table id="nodeTable">
        <thead>
          <tr>
            <th>Node</th><th>Config</th>
            <th>Generated</th><th>Delivered</th><th>Dropped</th>
            <th>PDR %</th><th>Avg Delay (s)</th><th>Avg Hops</th><th>Battery</th>
          </tr>
        </thead>
        <tbody id="tableBody"></tbody>
      </table>
    </div>
  </div>

  <!-- ── Interpretation ── -->
  <div class="section">
    <h2>Analysis &amp; Interpretation</h2>
    <div class="grid3" id="interpretation"></div>
  </div>

</div>

<footer>
  DTN-MeshNet &nbsp;|&nbsp; 15 Mobile Nodes + 2 Drones &nbsp;|&nbsp;
  Epidemic / Spray-and-Wait / Drone-Assisted Routing &nbsp;|&nbsp;
  OMNeT++ Simulation
</footer>

<script>
// ================================================================
//  DATA  (injected by Python)
// ================================================================
const DATA = __DATA__;

// ================================================================
//  HELPERS
// ================================================================
document.getElementById('gentime').textContent = new Date().toLocaleString();

const COLORS = {
  Epidemic:      '#4f8ef7',
  SprayAndWait:  '#f7914f',
  DroneAssisted: '#4ff7a0',
};
const ALPHA = { Epidemic:'#4f8ef780', SprayAndWait:'#f7914f80', DroneAssisted:'#4ff7a080' };

function avg(arr){ return arr.length ? arr.reduce((a,b)=>a+b,0)/arr.length : 0; }
function pct(v){ return v.toFixed(1)+'%'; }

// ================================================================
//  SUMMARY STATS
// ================================================================
const configs = Object.keys(DATA);
const allNodes = [];
configs.forEach(c => Object.keys(DATA[c]).forEach(n=>{
  allNodes.push({config:c, node:n, ...DATA[c][n]});
}));

const mobileNodes = allNodes.filter(n=>!n.node.startsWith('drone'));
const droneNodes  = allNodes.filter(n=> n.node.startsWith('drone'));

const overallPDR   = avg(allNodes.map(n=>n.pdr||0)).toFixed(1);
const overallDelay = avg(allNodes.filter(n=>n.avgDelay>0).map(n=>n.avgDelay)).toFixed(2);
const totalGen     = allNodes.reduce((s,n)=>s+(n.generated||0),0);
const totalDlv     = allNodes.reduce((s,n)=>s+(n.delivered||0),0);

document.getElementById('statGrid').innerHTML = `
  <div class="stat blue"><div class="val">${overallPDR}%</div><div class="lbl">Overall PDR</div></div>
  <div class="stat orange"><div class="val">${overallDelay}s</div><div class="lbl">Avg Delay</div></div>
  <div class="stat green"><div class="val">${totalDlv}</div><div class="lbl">Total Delivered</div></div>
  <div class="stat purple"><div class="val">${configs.length}</div><div class="lbl">Algorithms Tested</div></div>
`;

// ================================================================
//  PDR BAR
// ================================================================
const pdrByConfig = {};
configs.forEach(c=>{
  const vals = Object.values(DATA[c]).map(n=>n.pdr||0);
  pdrByConfig[c] = avg(vals);
});

new Chart(document.getElementById('pdrBar'),{
  type:'bar',
  data:{
    labels: configs,
    datasets:[{
      label:'Average PDR (%)',
      data: configs.map(c=>pdrByConfig[c].toFixed(1)),
      backgroundColor: configs.map(c=>COLORS[c]||'#888'),
      borderRadius: 8,
    }]
  },
  options:{
    responsive:true,
    plugins:{legend:{display:false},
      title:{display:true,text:'Average PDR by Algorithm',color:'#e0e4f0'}},
    scales:{
      y:{min:0,max:100,ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  PDR RADAR
// ================================================================
const nodeNames = [...new Set(allNodes.map(n=>n.node))].slice(0,8);
new Chart(document.getElementById('pdrRadar'),{
  type:'radar',
  data:{
    labels: nodeNames,
    datasets: configs.map(c=>({
      label: c,
      data: nodeNames.map(n=> DATA[c][n] ? (DATA[c][n].pdr||0) : 0),
      borderColor: COLORS[c]||'#888',
      backgroundColor: ALPHA[c]||'#88888840',
      pointBackgroundColor: COLORS[c]||'#888',
    }))
  },
  options:{
    responsive:true,
    plugins:{
      title:{display:true,text:'PDR per Node (Radar)',color:'#e0e4f0'},
      legend:{labels:{color:'#e0e4f0'}}
    },
    scales:{r:{
      ticks:{color:'#8890a4',backdropColor:'transparent'},
      grid:{color:'#2a2d3e'},
      pointLabels:{color:'#8890a4'},
      min:0, max:100
    }}
  }
});

// ================================================================
//  DELAY CHART
// ================================================================
new Chart(document.getElementById('delayChart'),{
  type:'bar',
  data:{
    labels: configs,
    datasets:[{
      label:'Avg Delay (s)',
      data: configs.map(c=>{
        const vals = Object.values(DATA[c]).map(n=>n.avgDelay||0).filter(v=>v>0);
        return avg(vals).toFixed(2);
      }),
      backgroundColor: configs.map(c=>COLORS[c]||'#888'),
      borderRadius: 8,
    }]
  },
  options:{
    responsive:true,
    plugins:{legend:{display:false},
      title:{display:true,text:'Average End-to-End Delay',color:'#e0e4f0'}},
    scales:{
      y:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  HOP CHART
// ================================================================
new Chart(document.getElementById('hopChart'),{
  type:'bar',
  data:{
    labels: configs,
    datasets:[{
      label:'Avg Hops',
      data: configs.map(c=>{
        const vals = Object.values(DATA[c]).map(n=>n.avgHops||0).filter(v=>v>0);
        return avg(vals).toFixed(2);
      }),
      backgroundColor: configs.map(c=>COLORS[c]||'#888'),
      borderRadius: 8,
    }]
  },
  options:{
    responsive:true,
    plugins:{legend:{display:false},
      title:{display:true,text:'Average Hop Count',color:'#e0e4f0'}},
    scales:{
      y:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  PER-NODE PDR
// ================================================================
const allNodeNames = [...new Set(allNodes.map(n=>n.node))];
new Chart(document.getElementById('nodeChart'),{
  type:'bar',
  data:{
    labels: allNodeNames,
    datasets: configs.map(c=>({
      label: c,
      data: allNodeNames.map(n=> DATA[c][n] ? (DATA[c][n].pdr||0).toFixed(1) : 0),
      backgroundColor: COLORS[c]||'#888',
      borderRadius:4,
    }))
  },
  options:{
    responsive:true,
    plugins:{
      title:{display:true,text:'PDR per Node across all Algorithms',color:'#e0e4f0'},
      legend:{labels:{color:'#e0e4f0'}}
    },
    scales:{
      y:{min:0,max:100,ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4',font:{size:10}},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  BATTERY CHART
// ================================================================
new Chart(document.getElementById('battChart'),{
  type:'line',
  data:{
    labels: allNodeNames,
    datasets: configs.map(c=>({
      label: c,
      data: allNodeNames.map(n=> DATA[c][n] ? (DATA[c][n].battery||0).toFixed(0) : 0),
      borderColor: COLORS[c]||'#888',
      backgroundColor: ALPHA[c]||'#88888820',
      tension: 0.3,
      fill: true,
      pointRadius: 3,
    }))
  },
  options:{
    responsive:true,
    plugins:{
      title:{display:true,text:'Remaining Battery per Node',color:'#e0e4f0'},
      legend:{labels:{color:'#e0e4f0'}}
    },
    scales:{
      y:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4',font:{size:10}},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  DRONE BAR
// ================================================================
const droneNames = [...new Set(droneNodes.map(n=>n.node))];
new Chart(document.getElementById('droneBar'),{
  type:'bar',
  data:{
    labels: droneNames.length ? droneNames : ['drone0','drone1'],
    datasets: configs.map(c=>({
      label: c,
      data: (droneNames.length ? droneNames : ['drone0','drone1'])
              .map(n=> DATA[c][n] ? (DATA[c][n].pdr||0).toFixed(1) : 0),
      backgroundColor: COLORS[c]||'#888',
      borderRadius:6,
    }))
  },
  options:{
    responsive:true,
    plugins:{
      title:{display:true,text:'Drone PDR by Algorithm',color:'#e0e4f0'},
      legend:{labels:{color:'#e0e4f0'}}
    },
    scales:{
      y:{min:0,max:100,ticks:{color:'#8890a4'},grid:{color:'#1e2135'}},
      x:{ticks:{color:'#8890a4'},grid:{color:'#1e2135'}}
    }
  }
});

// ================================================================
//  STATIC NODE MAP (SVG)
// ================================================================
const nodePositions = {
  m0:{x:80,y:120}, m1:{x:220,y:40},  m2:{x:360,y:120}, m3:{x:500,y:40},  m4:{x:580,y:120},
  m5:{x:80,y:240}, m6:{x:220,y:240}, m7:{x:360,y:240}, m8:{x:500,y:240}, m9:{x:580,y:240},
  m10:{x:80,y:360},m11:{x:220,y:360},m12:{x:360,y:360},m13:{x:500,y:360},m14:{x:580,y:360},
  drone0:{x:220,y:180}, drone1:{x:500,y:180}
};

const svgNodes = document.getElementById('staticNodes');
Object.entries(nodePositions).forEach(([name,{x,y}])=>{
  const isDrone = name.startsWith('drone');
  const firstConfig = configs[0];
  const pdr = DATA[firstConfig] && DATA[firstConfig][name] ? (DATA[firstConfig][name].pdr||0) : 0;
  const col = pdr > 60 ? '#4ff7a0' : pdr > 30 ? '#f7d14f' : '#f7714f';
  if(isDrone){
    svgNodes.innerHTML += `
      <circle cx="${x}" cy="${y}" r="22" fill="#4f8ef720" stroke="#4f8ef7" stroke-width="1.5" stroke-dasharray="4 2"/>
      <circle cx="${x}" cy="${y}" r="8" fill="#4f8ef7"/>
      <text x="${x}" y="${y+22}" text-anchor="middle" fill="#4f8ef7" font-size="9">${name}</text>`;
  } else {
    svgNodes.innerHTML += `
      <circle cx="${x}" cy="${y}" r="7" fill="${col}" opacity="0.9"/>
      <text x="${x}" y="${y+18}" text-anchor="middle" fill="#8890a4" font-size="8">${name}</text>`;
  }
});

// ================================================================
//  TABLE
// ================================================================
const tbody = document.getElementById('tableBody');
allNodes.forEach(n=>{
  const pdr = (n.pdr||0).toFixed(1);
  const badge = n.pdr>=60?'hi':n.pdr>=30?'mid':'lo';
  tbody.innerHTML += `<tr>
    <td><b>${n.node}</b></td>
    <td>${n.config}</td>
    <td>${n.generated||0}</td>
    <td>${n.delivered||0}</td>
    <td>${n.dropped||0}</td>
    <td><span class="badge ${badge}">${pdr}%</span></td>
    <td>${(n.avgDelay||0).toFixed(3)}</td>
    <td>${(n.avgHops||0).toFixed(2)}</td>
    <td>${(n.battery||0).toFixed(0)}</td>
  </tr>`;
});

// ================================================================
//  INTERPRETATION CARDS
// ================================================================
const bestPDR    = configs.reduce((a,b)=>pdrByConfig[a]>pdrByConfig[b]?a:b);
const bestDelay  = configs.reduce((a,b)=>{
  const da=avg(Object.values(DATA[a]).map(n=>n.avgDelay||0).filter(v=>v>0));
  const db=avg(Object.values(DATA[b]).map(n=>n.avgDelay||0).filter(v=>v>0));
  return da<db?a:b;
});
const bestBattery= configs.reduce((a,b)=>{
  const ba=avg(Object.values(DATA[a]).map(n=>n.battery||0));
  const bb=avg(Object.values(DATA[b]).map(n=>n.battery||0));
  return ba>bb?a:b;
});

document.getElementById('interpretation').innerHTML = `
  <div class="card">
    <h2 style="font-size:1rem">🏆 Best PDR</h2>
    <p style="font-size:1.6rem;color:var(--accent3);font-weight:700;margin:12px 0">${bestPDR}</p>
    <p style="color:var(--muted);font-size:0.85rem">
      Achieves highest packet delivery ratio (${pdrByConfig[bestPDR].toFixed(1)}%).
      ${bestPDR==='Epidemic'?'Flooding to all neighbours maximises delivery chances.':
        bestPDR==='DroneAssisted'?'Drone mobility bridges disconnected areas.':
        'Balanced copy distribution helps coverage.'}
    </p>
  </div>
  <div class="card">
    <h2 style="font-size:1rem">⚡ Lowest Delay</h2>
    <p style="font-size:1.6rem;color:var(--accent1);font-weight:700;margin:12px 0">${bestDelay}</p>
    <p style="color:var(--muted);font-size:0.85rem">
      Messages arrive fastest under this algorithm.
      ${bestDelay==='Epidemic'?'Flooding ensures the first copy arrives quickly.':
        bestDelay==='DroneAssisted'?'Drones fly across the area reducing waiting time.':
        'Limited copies reduce network congestion.'}
    </p>
  </div>
  <div class="card">
    <h2 style="font-size:1rem">🔋 Best Battery</h2>
    <p style="font-size:1.6rem;color:var(--accent2);font-weight:700;margin:12px 0">${bestBattery}</p>
    <p style="color:var(--muted);font-size:0.85rem">
      Nodes retain most battery under this algorithm.
      ${bestBattery==='SprayAndWait'?'Limited copies mean fewer transmissions and less drain.':
        bestBattery==='Epidemic'?'Despite flooding, short sim time limits drain.':
        'Drone offloading reduces mobile node transmissions.'}
    </p>
  </div>
`;
</script>
</body>
</html>
"""

# ================================================================
#  MAIN
# ================================================================
def build_data_from_logs(logs_dict):
    """logs_dict = { 'Epidemic': text, 'SprayAndWait': text, ... }"""
    data = {}
    for config, text in logs_dict.items():
        data[config] = parse_log(text)
    return data

def build_data_from_sca(folder):
    raw = load_sca_folder(folder)
    data = {}
    for key, row in raw.items():
        cfg  = row.get('config','Unknown')
        node = row.get('node','?')
        if cfg not in data: data[cfg] = {}
        data[cfg][node] = {
            'generated': int(row.get('generated',0)),
            'delivered': int(row.get('delivered',0)),
            'dropped':   int(row.get('dropped',0)),
            'stored':    int(row.get('stored',0)),
            'pdr':       float(row.get('PDR_%',0)),
            'avgDelay':  float(row.get('avgDelay_s',0)),
            'avgHops':   float(row.get('avgHops',0)),
            'battery':   float(row.get('batteryLeft',0)),
        }
    return data

def generate_html(data, outfile='DTN_Report.html'):
    js_data = json.dumps(data, indent=2)
    html = HTML.replace('__DATA__', js_data)
    with open(outfile, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] Report saved: {outfile}")
    print(f"     Open in browser: file://{os.path.abspath(outfile)}")

# ---- CLI ----
if __name__ == '__main__':
    # Try SCA folder first
    results_dir = 'results'
    if len(sys.argv) > 1:
        results_dir = sys.argv[1]

    data = {}

    if os.path.isdir(results_dir):
        print(f"[INFO] Reading SCA files from: {results_dir}")
        data = build_data_from_sca(results_dir)

    if not data:
        # Try reading paste logs from text files
        configs_found = {}
        for fname in ['epidemic.txt','sprayandwait.txt','droneassisted.txt']:
            if os.path.exists(fname):
                cname = fname.replace('.txt','').replace('sprayandwait','SprayAndWait')\
                             .replace('epidemic','Epidemic')\
                             .replace('droneassisted','DroneAssisted')
                with open(fname) as f:
                    configs_found[cname] = f.read()
        if configs_found:
            data = build_data_from_logs(configs_found)

    if not data:
        print("[WARN] No results found. Generating demo report with sample data...")
        # Sample data for demonstration
        import random
        random.seed(42)
        node_ids = [f'm{i}' for i in range(15)] + ['drone0','drone1']
        configs_demo = {
            'Epidemic':      {n: {'generated':25,'delivered':int(25*random.uniform(0.5,0.85)),
                                  'dropped':random.randint(20,80),'stored':random.randint(150,300),
                                  'pdr':random.uniform(50,85),'avgDelay':random.uniform(1,6),
                                  'avgHops':random.uniform(0.3,2),'battery':random.uniform(2800,2950)} for n in node_ids},
            'SprayAndWait':  {n: {'generated':25,'delivered':int(25*random.uniform(0.2,0.5)),
                                  'dropped':random.randint(5,30),'stored':random.randint(80,180),
                                  'pdr':random.uniform(20,50),'avgDelay':random.uniform(5,20),
                                  'avgHops':random.uniform(0.5,2.5),'battery':random.uniform(2920,2970)} for n in node_ids},
            'DroneAssisted': {n: {'generated':25,'delivered':int(25*random.uniform(0.4,0.80)),
                                  'dropped':random.randint(30,90),'stored':random.randint(150,280),
                                  'pdr':random.uniform(40,80),'avgDelay':random.uniform(1,8),
                                  'avgHops':random.uniform(0.2,1.5),'battery':random.uniform(2880,2960)} for n in node_ids},
        }
        # Fix drones
        for cfg in configs_demo:
            for d in ['drone0','drone1']:
                configs_demo[cfg][d]['pdr'] = random.uniform(15,40)
                configs_demo[cfg][d]['battery'] = random.uniform(14500,15000)
        data = configs_demo

    generate_html(data)
