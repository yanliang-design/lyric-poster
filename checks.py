from main import (
  tokenize,
  count_word_frequencies,
  find_visual_keywords,
  make_design
)

#每次测试依次包含：输入、预期主题、预期关键词次数
cases = [
  ("Sun, sun, rain.", "sun", 2),
  ("Sun, rain, rain.", "rain", 2),
  ("Sunlight, sunshine, rain.", "sun", 2),
  ("Snowflakes fall softly.", "snow", 1),
  ("Snow, rain.", "snow", 1),
  ("A quiet moment to breathe.", "default", 0),
  ("A raindrop falls.", "rain", 1),
  ("Sun—rain—rain.", "rain", 2),
  ("“Rain” falls softly.", "rain", 1)
]

assert tokenize("   !!! 123   ") == [], "数字和符号应被过滤"
assert tokenize("I’m here") == ["i'm", "here"], "撇号应统一"

for text, expected_theme, expected_count in cases:
  words = tokenize(text)
  frequencies = count_word_frequencies(words)
  keywords = find_visual_keywords(frequencies)
  design = make_design(keywords)

  assert design["theme"] == expected_theme, (
    f"主题不符合预期：{text},实际为{design['theme']}"
  )

  assert design["keyword_count"] == expected_count, (
    f"关键词次数不符合预期：{text}"
  )

  print("通过：", text)

print(f"全部 {len(cases)} 项主题检查及 2 项分词检查通过。")