"""Check pixel-grid colour/alpha invariants on actual exported frames."""
from pathlib import Path
import argparse,json
from pixel_data import pixels_of
from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument('output',nargs='?',type=Path,
                    default=Path(__file__).resolve().parents[1]/'output/pet-pixel-complete')
out=parser.parse_args().output.resolve()
manifest=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
counts={}
for state in manifest['states']:
    colours=set()
    for k in range(state['frame_count']):
        frame=Image.open(out/f'frames/{state["id"]}-48-{k}.png')
        colours.update((r,g,b) for r,g,b,a in pixels_of(frame) if a)
    counts[state['id']]=len(colours)
for state in manifest['states']:
    budget=state.get('pixel_palette_colors')
    if budget is not None:
        assert counts[state['id']]<=budget,(state['id'],counts[state['id']],budget)
for path in (out/'frames').glob('*.png'):
    assert set(pixels_of(Image.open(path).getchannel('A')))<={0,255},path
animated=[s for s in manifest['states'] if s['animated']]
if len(manifest["states"]) != 17 or len(counts) != 17:
    raise ValueError("需要 17 个不同的状态")
for state in manifest["states"]:
    seq, ticks = state["sequence"], state["ticks"]
    if not seq or len(seq) != len(ticks) or any(type(n) is not int or n < 1 for n in ticks):
        raise ValueError("动画帧和延时不匹配")
    if any(type(n) is not int or not 0 <= n < state["frame_count"] for n in seq):
        raise ValueError("帧序号超出范围")
    if state["animated"] and state["unique_frame_count"] < 2:
        raise ValueError("动画至少需要两个可区分的画面")
report={'palette_max_opaque_colors_at_48px':max(counts.values()),
        'palette_budgets':{s['id']:s.get('pixel_palette_colors') for s in manifest['states']},
        'all_preview_alpha_binary':True,
        'unique_animated_frames':{s['id']:s['unique_frame_count'] for s in animated},
        'action_peak_fps':{s['id']:s['peak_fps'] for s in animated},
        'all_states_animated':len(animated)==17}
(out/'pixel-quality.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
