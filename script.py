import random
import os
import shutil

# ==============================================================================
# 技術解説: (スクリプト本体の解説は前回の回答を参照)
# このスクリプトは、単一のHTMLを生成するだけでなく、複数のゲームインスタンスと
# それらを束ねるインデックスページを同時に生成する「静的サイトジェネレータ」
# としての機能を持っています。
#
# 【バッチ処理】
# - メイン処理部分でループを実行し、`generate_game_html`関数を複数回呼び出す
#   ことで、異なる地雷配置のゲームを量産します。
#
# 【インデックス生成】
# - `generate_index_html`関数が、マインスイーパ風のデザインを持つトップページを
#   動的に生成します。CSS in HTML形式で、外部ファイルへの依存がない
#   自己完結型のページを作成します。
#
# 【自己コピー機能】
# - `shutil.copy(__file__, ...)` を使用し、スクリプト自身を実行時に出力先へ
#   コピーします。これにより、インデックスページに設置されたダウンロードリンクが
#   正しく機能するようになります。
# ==============================================================================

# --- ゲーム設定 ---
WIDTH = 10
HEIGHT = 10
MINES = 15
GAME_COUNT = 9  # 生成するゲームの数 - 1 (10は二桁なので、レイアウトがね崩れることにきづいたんですよ。応急処置ですわよ！！)

# --- 出力先ディレクトリ ---
OUTPUT_DIR = "minesweeper_collection"

# --- テンプレート ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>HTML/CSS Minesweeper ({width}x{height}, {mines} mines)</title>
<style>
  :root {{ --cell-size: 35px; }}
  body {{
    font-family: 'Courier New', Courier, monospace;
    display: flex; flex-direction: column; align-items: center;
    justify-content: center; min-height: 100vh; margin: 0; background: #f0f0f0;
  }}
  .container {{
    padding: 20px; background: #c0c0c0;
    border-style: solid; border-color: #fff #808080 #808080 #fff;
    border-width: 3px;
  }}
  .controls {{
    margin-bottom: 15px; padding: 5px;
    border-style: solid; border-color: #808080 #fff #fff #808080;
    border-width: 2px;
    display: flex; justify-content: center; gap: 10px;
  }}
  .controls label {{
    cursor: pointer; padding: 5px; user-select: none;
    border: 2px solid transparent;
  }}
  #mode-dig:checked ~ .container .controls label[for="mode-dig"],
  #mode-flag:checked ~ .container .controls label[for="mode-flag"] {{
    border-style: solid; border-color: #808080 #fff #fff #808080;
    background: #e0e0e0;
  }}
  .mode-toggle {{ display: none; }}
  .board {{
    display: grid;
    grid-template-columns: repeat({width}, var(--cell-size));
    grid-template-rows: repeat({height}, var(--cell-size));
    gap: 1px; background-color: #808080; border: 1px solid #000;
  }}
  .cell {{ position: relative; }}
  .cell input {{ display: none; }}
  .cell .cover, .cell .flag-cover {{
    position: absolute; top: 0; left: 0;
    width: 100%; height: 100%; cursor: pointer;
    background-color: #c0c0c0;
    border-style: solid; border-color: #fff #808080 #808080 #fff;
    border-width: 3px; box-sizing: border-box;
    display: grid; place-items: center;
  }}
  .cell .value {{
    position: absolute; top: 0; left: 0;
    width: 100%; height: 100%; box-sizing: border-box;
    border: 1px solid #808080;
    display: none; place-items: center;
    font-size: 20px; font-weight: bold; user-select: none;
    background: #e0e0e0;
  }}
  .flag-cover {{ z-index: -1; opacity: 0; }}
  #mode-flag:checked ~ .container .cell .cover {{ z-index: -1; opacity: 0; }}
  #mode-flag:checked ~ .container .cell .flag-cover {{ z-index: 1; opacity: 1; }}
  .cell input.open:checked ~ .cover,
  .cell input.open:checked ~ .flag-cover {{ display: none; }}
  .cell input.open:checked ~ .value {{ display: grid; }}
  .cell input.flag:checked + .flag-cover::after {{ content: '🚩'; font-size: 18px; }}
  .cell input.flag:checked ~ .cover {{ display: none; }}
  .value[data-count="1"] {{ color: #0000ff; }}
  .value[data-count="2"] {{ color: #008000; }}
  .value[data-count="3"] {{ color: #ff0000; }}
  .value[data-count="4"] {{ color: #000080; }}
  .message-overlay {{
    display: none; position: fixed;
    top: 50%; left: 50%; transform: translate(-50%, -50%);
    color: white; padding: 20px; font-size: 2em; z-index: 10;
    pointer-events: none;
  }}
  .game-over-message {{ background: rgba(255, 0, 0, 0.8); }}
  .game-clear-message {{ background: rgba(0, 180, 0, 0.8); }}
  .container:has(.cell.mine input.open:checked) .game-over-message {{ display: block; }}
  .container:has(.cell.mine input.open:checked) .cell.mine .value {{ display: grid; }}
  .container:has(.cell.mine input.open:checked) .cell.mine input.open:checked ~ .value {{ background-color: red; }}
  .container:not(:has(.cell.mine input.open:checked)):not(:has(.cell.safe input.open:not(:checked))) .game-clear-message {{ display: block; }}
  .container:has(.message-overlay[style*="display: block"]) .board {{ pointer-events: none; }}
{css_zero_logic}
</style>
</head>
<body>
<input type="radio" name="mode" id="mode-dig" class="mode-toggle" checked>
<input type="radio" name="mode" id="mode-flag" class="mode-toggle">
<div class="container">
  <div class="controls">
    <label for="mode-dig">⛏️ 掘る</label>
    <label for="mode-flag">🚩 旗</label>
  </div>
  <form autocomplete="off">
    <div class="board">
{board_html}
    </div>
  </form>
  <div class="message-overlay game-over-message">GAME OVER</div>
  <div class="message-overlay game-clear-message">GAME CLEAR!</div>
</div>
</body>
</html>
"""

INDEX_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>HTML/CSS Minesweeper Collection</title>
<style>
  body {{
    font-family: 'Courier New', Courier, monospace;
    background: #808080;
    display: grid;
    place-items: center;
    min-height: 100vh;
    margin: 0;
  }}
  .container {{
    width: 80%;
    max-width: 600px;
    padding: 20px;
    background: #c0c0c0;
    border-style: solid;
    border-color: #fff #808080 #808080 #fff;
    border-width: 3px;
    text-align: center;
  }}
  h1 {{
    border-style: solid;
    border-color: #808080 #fff #fff #808080;
    border-width: 2px;
    padding: 10px;
    margin-top: 0;
  }}
  .game-list {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
    gap: 15px;
    list-style: none;
    padding: 0;
    margin: 30px 0;
  }}
  .game-list a {{
    display: block;
    padding: 20px 10px;
    background-color: #c0c0c0;
    border-style: solid;
    border-color: #fff #808080 #808080 #fff;
    border-width: 3px;
    text-decoration: none;
    color: #000;
    font-weight: bold;
    font-size: 1.2em;
  }}
  .game-list a:active {{
    border-color: #808080 #fff #fff #808080;
    background-color: #e0e0e0;
  }}
   .explanation-box {{
    margin: 30px 0;
    padding: 15px;
    text-align: left;
    border-style: solid;
    border-color: #808080 #fff #fff #808080;
    border-width: 2px;
  }}
  .explanation-box h2 {{
    margin-top: 0;
    text-align: center;
    font-size: 1.1em;
    padding-bottom: 5px;
    border-bottom: 1px solid #808080;
  }}
  .explanation-box ul {{
    margin: 10px 0 0;
    padding-left: 25px;
    font-size: 0.9em;
  }}
  .explanation-box li {{
    margin-bottom: 0.5em;
  }}
  footer {{
    margin-top: 30px;
    font-size: 0.9em;
    color: #333;
  }}
  footer a {{ color: #0000ff; }}
</style>
</head>
<body>
<div class="container">
  <h1>HTML/CSS Minesweeper Collection</h1>
  <ul class="game-list">
{game_links}
  </ul>
{explanation_html}
  <footer>
    <!-- Made by のほうがいいとかいわないでちょ -->
    <p>This tool was made by <a href="https://x.com/AruihaYoru" target="_blank" rel="noopener noreferrer">AruihaYoru (x.com/AruihaYoru)</a></p>
    <p><a href="{script_name}" download>Download Python file</a></p>
  </footer>
</div>
</body>
</html>
"""

EXPLANATION_HTML = """
  <div class="explanation-box">
    <h2>このゲームの仕組み</h2>
    <p>
      このマインスイーパは、ほとんどの場合でゲームを作るのに必要な<strong>「JavaScript」というプログラムを一行も使っていません。</strong>
    </p>
    <ul>
      <li>
        <strong>秘密のチェックボックス：</strong><br>
        ゲームのマス１つ１つは、実は「見えないチェックボックス」になっています。アンケートなどで見かける、あの四角いチェック欄です。
        <input type="checkbox"></input>
        これですわよ！
      </li>
      <li>
        <strong>「もし～なら、こうする」というルール：</strong><br>
        ウェブページの見た目を決める「CSS」に、たくさんのルールを書き込んであります。<br>
        例えば、「<strong>もし</strong> 隠れたチェックボックスにチェックが付いたら、<strong>なら</strong> グレーのフタを消して、中の数字や爆弾を見せる」といった具合です。クリックするたびに、このルールが発動します。
      </li>
      <li>
        <strong>賢い見張り番：</strong><br>
        最新のCSSには「見張り番」のような賢い機能があります。この見張り番が常に盤面全体をチェックしていて、「<strong>もし</strong> 爆弾のマスが開かれてしまったら、<strong>なら</strong>『GAME OVER』を出す」というルールでゲームオーバーを判定しています。クリア判定も同じ仕組みです。
      </li>
    </ul>
    <p>
      つまり、たくさんの「チェックボックス」と、たくさんの「もし～ならルール」だけで、このゲームは成り立っているのです。
    </p>
    <p>
      クリアチェックはしておりません。難しいのでね。
    </p>
  </div>
"""

def generate_game_html(width, height, mines, filename):
    board_flat = [True] * mines + [False] * (width * height - mines)
    random.shuffle(board_flat)
    board = [board_flat[y * width : (y + 1) * width] for y in range(height)]
    count_board = [[0] * width for _ in range(height)]

    for y in range(height):
        for x in range(width):
            if board[y][x]:
                count_board[y][x] = -1
                continue
            count = 0
            for dy in [-1, 0, 1]:
                for dx in [-1, 0, 1]:
                    if dx == 0 and dy == 0: continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < width and 0 <= ny < height and board[ny][nx]:
                        count += 1
            count_board[y][x] = count

    board_html_parts = []
    for y in range(height):
        for x in range(width):
            open_id, flag_id = f"o-{y}-{x}", f"f-{y}-{x}"
            count, is_mine = count_board[y][x], (count_board[y][x] == -1)
            cell_class = "cell" + (" mine" if is_mine else " safe")
            value_content = "💣" if is_mine else (str(count) if count > 0 else "")
            data_count = '' if is_mine or count == 0 else f'data-count="{count}"'
            
            cell_html = f'''    <div class="{cell_class}" id="cell-{y}-{x}">
      <input type="checkbox" id="{open_id}" class="open">
      <input type="checkbox" id="{flag_id}" class="flag">
      <label for="{flag_id}" class="flag-cover"></label>
      <label for="{open_id}" class="cover"></label>
      <div class="value" {data_count}>{value_content}</div>
    </div>'''
            board_html_parts.append(cell_html)
    board_html = "\n".join(board_html_parts)
    
    css_zero_logic_parts = []
    for y in range(height):
        for x in range(width):
            if count_board[y][x] != 0: continue
            current_open_id_selector = f"#o-{y}-{x}:checked"
            neighbor_cell_selectors = []
            for dy in [-1, 0, 1]:
                for dx in [-1, 0, 1]:
                    if dx == 0 and dy == 0: continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < width and 0 <= ny < height:
                        neighbor_cell_selectors.append(f"#cell-{ny}-{nx}")
            
            if neighbor_cell_selectors:
                css_zero_logic_parts.append(f"{current_open_id_selector} ~ {{{', '.join(s + ' .value' for s in neighbor_cell_selectors)}}} {{ display: grid; }}")
                css_zero_logic_parts.append(f"{current_open_id_selector} ~ {{{', '.join(s + ' .cover, ' + s + ' .flag-cover' for s in neighbor_cell_selectors)}}} {{ display: none; }}")

    css_zero_logic = "\n".join(css_zero_logic_parts).replace("{","").replace("}","")
    
    final_html = HTML_TEMPLATE.format(
        width=width, height=height, mines=mines,
        board_html=board_html, css_zero_logic=css_zero_logic
    )
    with open(filename, "w", encoding="utf-8") as f:
        f.write(final_html)

def generate_index_html(num_games, script_name):
    links = []
    for i in range(0, num_games + 1):
        filename = f"game_{i}.html"
        links.append(f'    <li><a href="{filename}">STAGE {i}</a></li>')
    
    game_links_html = "\n".join(links)
    
    index_html_content = INDEX_TEMPLATE.format(
        game_links=game_links_html,
        script_name=script_name,
        explanation_html=EXPLANATION_HTML
    )
    
    with open(os.path.join(OUTPUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html_content)

def main():
    # 出力用ディレクトリを作成（存在すれば削除して再作成）
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)

    print(f"ディレクトリ '{OUTPUT_DIR}' を作成しました。")

    # ゲームファイルをバッチ生成
    for i in range(0, GAME_COUNT + 1):
        filename = os.path.join(OUTPUT_DIR, f"game_{i}.html")
        generate_game_html(WIDTH, HEIGHT, MINES, filename)
        print(f" - {filename} を生成しました。")

    # インデックスファイルを生成
    script_basename = os.path.basename(__file__)
    generate_index_html(GAME_COUNT, script_basename)
    print(f" - {os.path.join(OUTPUT_DIR, 'index.html')} を生成しました。")

    # このスクリプト自体をコピー
    shutil.copy(__file__, os.path.join(OUTPUT_DIR, script_basename))
    print(f" - スクリプトファイル '{script_basename}' を出力ディレクトリにコピーしました。")

    print("\n完了！")
    print(f"'{OUTPUT_DIR}' ディレクトリ内の 'index.html' をブラウザで開いてください。")


if __name__ == "__main__":
    main()