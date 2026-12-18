import json

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pathlib import Path

import random

TEXT_LAYOUT = {
    "width": 460,
    "height": 260,
    "top": 660,
    "color": (43, 64, 78)
}

#写一个“文字变单词”的函数
def tokenize(text):
    """整理英文文本，保留英文字母和单词内部的撇号。"""
    cleaned_text = text.lower().replace("’", "'")

    for mark in ',.!?;:—–-"“”()[]{}':
        cleaned_text = cleaned_text.replace(mark, " ")

    words = []

    for word in cleaned_text.split():
        word = word.strip("'")
        letters = word.replace("'", "")

        if letters.isascii() and letters.isalpha():
            words.append(word)

    return words

#写一个“单词变词频”的函数
def count_word_frequencies(words):
  '''统计每个单词出现的次数'''
  frequencies = {}

  for word in words:
    if word in frequencies:
      frequencies[word] += 1
    else:
      frequencies[word] = 1

  return frequencies

#添加一个意向词库对应函数
def find_visual_keywords(frequencies):
  '''把相关表达归入同一视觉主题，并合并词频。'''
  keyword_groups = {
    "sun": {"sun", "suns", "sunlight", "sunshine"},
    "rain": {"rain", "rains", "rainy", "raindrop", "raindrops"},
    "snow": {"snow", "snowy", "snowflake", "snowflakes"}
  }

  keywords = {}

  for keyword, variants in keyword_groups.items():
    total = 0

    for word, count in frequencies.items():
      if word in variants:
        total += count

    if total > 0:
      keywords[keyword] = total

  return keywords

#把筛选意向词转为海报设计参数
#让不同关键词生成不同主题，并用词频决定哪个主题优先
def make_design(visual_keywords):
  '''根据意向词频，选择对应的设计方案'''
  rules = {
    "snow": {
      "theme": "snow",
      "shape": "snow_field",
      "background": (246, 241, 233),
      "foreground": (154, 188, 206)
    },
    "rain": {
      "theme": "rain",
      "shape": "ripple",
      "background": (232, 240, 243),
      "foreground": (87, 155, 197)
    },
    "sun": {
      "theme": "sun",
      "shape": "sun_disc",
      "background": (250, 240, 225),
      "foreground": (239, 156, 112)
    }
  }

  #没有匹配关键词时使用的方案
  selected_design = {
    "theme": "default",
    "shape": "soft_circle",
    "background": (246, 241, 233),
    "foreground": (238, 188, 175)
  }

  highest_count = 0

  for keyword, design in rules.items():
    count = visual_keywords.get(keyword, 0)

    if count > highest_count:
      highest_count = count
      selected_design = design

  selected_design["keyword_count"] = highest_count
  return selected_design


#按实际文字宽度自动换行
def wrap_text(text, painter, font, max_width):
    """按像素宽度拆分英文文本，返回每行文字组成的列表。"""
    lines = []
    current_line = ""

    for word in text.split():
        candidate = (current_line + " " + word).strip()

        left, top, right, bottom = painter.textbbox(
            (0, 0),
            candidate,
            font=font
        )

        if right - left <= max_width:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    # 所有单词处理完后，收好最后一行
    if current_line:
        lines.append(current_line)

    # 最后才返回结果
    return lines

#把背景光晕调淡，让水波成为视觉主体，同时学习用 Python 混合两种颜色
def mix_colors(base, accent, amount):
  '''混合两个RGB颜色,amount表示强调色的比例.'''
  channels = []

  for index in range(3):
    value = (
      base[index] * (1 - amount)
      + accent[index] * amount
    )
    channels.append(round(value))

  return tuple(channels)
#结果颜色 = 底色 × 底色比例 + 强调色 × 强调色比例

#添加柔和的冷暖色光晕
def create_background(design):
  '''绘制色块，再模糊成柔和的背景光晕。'''
  background = Image.new(
    "RGB",
    (800, 1000),
    design["background"]
  )

  brush = ImageDraw.Draw(background)

  #混合出比前景更淡的光晕颜色
  glow_color = mix_colors(
    design["background"],
    design["foreground"],
    0.35
  )

  brush.ellipse(
    (60, 160, 570, 650),
    fill = glow_color
  )

  background = background.filter(
    ImageFilter.GaussianBlur(100)
  )

  return background

#加入细颗粒纹理，让平滑的色块更接近参考图的印刷质感
def add_grain(image, strength=8):
  '''给RGB图片添加细颗粒，返回一张新图片。'''
  result = image.copy()
  pixels = result.load()
  rng = random.Random(42)

  for y in range(result.height):
    for x in range(result.width):
      red, green, blue = pixels[x, y]

      noise = rng.randint(-strength, strength)

      red = max(0, min(255, red + noise))
      green = max(0, min(255, green + noise))
      blue = max(0, min(255, blue + noise))

      pixels[x, y] = (red, green, blue)

  return result

#添加一个加载字体的函数
def load_lyric_font(size):
  '''尝试加载Georgia，失败时使用默认字体'''
  font_path = "/System/Library/Fonts/Supplemental/Georgia.ttf"

  try:
    font = ImageFont.truetype(font_path, size=size)
  except OSError:
    print("Georgia字体未能加载，暂时使用默认字体。")
    font = ImageFont.load_default(size=size)

  return font

#当文字恰好分成两行时，尝试不同断点，选出宽度更接近的一组
def balance_two_lines(lines, painter, font, max_width):
  '''如果恰好有两行，寻找宽度更均衡的断行位置。'''
  if len(lines) != 2:
    return lines

  words = " ".join(lines).split()
  best_lines = lines
  best_difference = float("inf")

  for split_at in range(1, len(words)):
    first = " ".join(words[:split_at])
    second = " ".join(words[split_at:])

    first_box = painter.textbbox((0, 0), first, font=font)
    second_box = painter.textbbox((0, 0), second, font=font)
    first_width = first_box[2] - first_box[0]
    second_width = second_box[2] - second_box[0]

    if first_width <= max_width and second_width <= max_width:
      difference = abs(first_width - second_width)

      if difference < best_difference:
        best_difference = difference
        best_lines = [first, second]

  return best_lines

#添加一个绘雪函数
def draw_snow(canvas, design):
  '''绘制错落分布的雪点，返回柔化后的图片。'''
  painter = ImageDraw.Draw(canvas)

  #每个元祖依次保存：横坐标、纵坐标、半径
  flakes = [
    (270, 240, 10),
    (445, 285, 18),
    (560, 220, 8),
    (220, 405, 16),
    (390, 420, 30),
    (555, 465, 12),
    (315, 560, 9)
  ]

  for x, y, radius in flakes:
    strength = 0.4 + 0.5 * (radius / 30)

    color = mix_colors(
      design["background"],
      design["foreground"],
      strength
    )

    painter.ellipse(
      (
        x - radius,
        y - radius,
        x + radius,
        y + radius
      ),
    fill=color
    )

  return canvas.filter(ImageFilter.GaussianBlur(3))

#给歌词划定一个区域：宽 460 像素，高 260 像素，从纵坐标 660 开始
def fit_lyric_text(lyric, painter, max_width, max_height):
  '''寻找能完整容纳歌词的最大候选字号。'''
  for size in range(32, 17, -2):
    font = load_lyric_font(size)
    lines = wrap_text(lyric, painter, font, max_width)
    lines = balance_two_lines(lines, painter, font, max_width)

    widest = 0
    tallest = 0

    for line in lines:
      left, top, right, bottom = painter.textbbox(
        (0, 0), line, font=font
      )
      widest = max(widest, right - left)
      tallest = max(tallest, bottom - top)

    line_spacing = max(round(size * 1.45), tallest)
    text_height = (len(lines) - 1) * line_spacing + tallest

    if widest <= max_width and text_height <= max_height:
      return font, lines, line_spacing

  raise ValueError("歌词过长，或单个单词过宽，请缩短后重试。")

# 添加绘图函数
def render_poster(design, lyric):
  '''根据设计参数绘制草图，保存图片并返回路径'''

  canvas = create_background(design)

  painter = ImageDraw.Draw(canvas)

  if design["shape"] == "ripple":
    word_count = len(tokenize(lyric))
    ripple_count = 3 + word_count % 4

    for index in range(ripple_count):
      radius = round(
        70 + index * (250 - 70) / (ripple_count - 1)
      )

      bounds = (
        400 - radius,
        440 - radius // 3,
        400 + radius,
        440 + radius // 3
      )

      #内圈清晰，外圈逐渐变淡，边缘稍微柔化
      #从最内圈的0，逐渐变化到最外圈的1
      progress = index / (ripple_count - 1)

      #前景色比例从100%降到30%
      strength = 1 - progress * 0.7

      ripple_color = mix_colors(
        design["background"],
        design["foreground"],
        strength
      )

      painter.ellipse(
        bounds,
        outline=ripple_color,
        width=4
      )

    #添加轻微模糊:所有水波画完后，统一柔化一次
    canvas = canvas.filter(
      ImageFilter.GaussianBlur(1.2)
    )

  elif design["shape"] == "sun_disc":
    count = design["keyword_count"]

    #每重复一次增加15像素，最多计算4次
    radius = 100 + min(count, 4) * 15

    center_x = 400
    center_y = 400

    bounds = (
      center_x - radius,
      center_y - radius,
      center_x + radius,
      center_y + radius
    )

    painter.ellipse(
      bounds,
      fill=design["foreground"]
    )

    canvas = canvas.filter(
      ImageFilter.GaussianBlur(3)
    )

  elif design["shape"] == "snow_field":
    canvas = draw_snow(canvas, design)

  else:
    painter.ellipse(
      (220, 260, 580, 620),
      fill=design["foreground"]
    )

    canvas = canvas.filter(
      ImageFilter.GaussianBlur(25)
    )

  #在当前画布上绘制文字
  canvas = add_grain(canvas, strength=6)

  painter = ImageDraw.Draw(canvas)

  #测量文字实际占据的范围
  font, lines, line_spacing = fit_lyric_text(
  lyric,
  painter,
  max_width=TEXT_LAYOUT["width"],
  max_height=TEXT_LAYOUT["height"]
  )

  text_y = TEXT_LAYOUT["top"]
  print("排版行数：", len(lines))

  for line in lines:
    left, top, right, bottom = painter.textbbox(
      (0, 0),
      line,
      font=font
    )

    text_width = right - left
    if len(lines) <= 2:
      #一至两行：居中，保持断句的凝聚感
      text_x = (canvas.width - text_width) // 2 - left
    else:
      #三行及以上：在居中的文字区域内左对齐
      text_x = (canvas.width - TEXT_LAYOUT["width"]) // 2 - left

    painter.text(
      (text_x, text_y - top),
      line,
      font=font,
      fill=TEXT_LAYOUT["color"]
    )

    text_y += line_spacing

  #在main.py所在文件夹中创建outputs文件夹
  output_dir = Path(__file__).resolve().parent / "outputs"
  output_dir.mkdir(exist_ok=True)

  theme = design["theme"]
  number = 1
  output_path = output_dir / f"{theme}_{number:03d}.png"

  #如果文件已经存在，继续尝试下一个编号
  while output_path.exists():
    number += 1
    output_path = output_dir / f"{theme}_{number:03d}.png"

  canvas.save(output_path)

  #收集这张海报的生成信息
  report = {
    "lyric": lyric,
    "word_count": len(tokenize(lyric)),
    "design": design,
    "text_lines": lines,
    "canvas_size": [canvas.width, canvas.height]
  }

  #使用与图片相同的文件名，只更换扩展名
  report_path = output_path.with_suffix(".json")

  report_text = json.dumps(
    report,
    ensure_ascii=False,
    indent=2
  )

  report_path.write_text(report_text, encoding="utf-8")

  return output_path


#把两个函数连接起来
def main():
  print("歌词海报生成器：输入英文歌词，输入q退出。")

  while True:
    original_text = input("\n请输入歌词：").strip()

    if original_text.lower() == "q":
      print("已退出，生成的海报保存在outputs文件夹。")
      break

    words = tokenize(original_text)

    if not words:
      print("没有找到单词，请重新输入。")
      continue

    frequencies = count_word_frequencies(words)
    visual_keywords = find_visual_keywords(frequencies)
    design = make_design(visual_keywords)
    print("当前绘图形状：", design["shape"])

    print("单词数量：", len(words))
    print("意象词频：", visual_keywords)
    print("选择主题：", design["theme"])

    try:
      output_path = render_poster(design, original_text)
    except ValueError as error:
      print("未生成海报：", error)
      continue

    print("Poster saved:", output_path)

if __name__ == "__main__":
  main()
