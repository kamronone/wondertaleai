"""Versioned public-domain story quiz. Do not edit v1 once invites exist."""
QUEST_ID = "three-pigs-v1"
TITLES = {"ru": "Три поросёнка", "uz": "Uç çöçqa", "en": "The Three Little Pigs"}
QUESTIONS = [
  [
    [
      "Сколько поросят в сказке?",
      "Один",
      "Три",
      "Семь"
    ],
    [
      "Ertakda neçta çöçqa bor?",
      "Bitta",
      "Uçta",
      "Yettita"
    ],
    [
      "How many little pigs are there?",
      "One",
      "Three",
      "Seven"
    ],
    1
  ],
  [
    [
      "Из чего построен первый домик?",
      "Солома",
      "Кирпич",
      "Камень"
    ],
    [
      "Birinçi uy nimadan qurilgan?",
      "Somon",
      "Ğişt",
      "Toş"
    ],
    [
      "What is the first house made of?",
      "Straw",
      "Bricks",
      "Stone"
    ],
    0
  ],
  [
    [
      "Кто приходит к домикам?",
      "Лиса",
      "Медведь",
      "Волк"
    ],
    [
      "Uylar oldiga kim keladi?",
      "Tulki",
      "Ayiq",
      "Böri"
    ],
    [
      "Who visits the houses?",
      "Fox",
      "Bear",
      "Wolf"
    ],
    2
  ],
  [
    [
      "Из чего сделан второй домик?",
      "Лёд",
      "Ветки",
      "Стекло"
    ],
    [
      "Ikkinçi uy nimadan qurilgan?",
      "Muz",
      "Şoxlar",
      "Şişa"
    ],
    [
      "What is the second house made of?",
      "Ice",
      "Sticks",
      "Glass"
    ],
    1
  ],
  [
    [
      "Как волк пытается разрушить домики?",
      "Дует",
      "Рисует",
      "Поёт"
    ],
    [
      "Böri uylarni qanday buzmoqçi?",
      "Puflaydi",
      "Rasm çizadi",
      "Qöşiq aytadi"
    ],
    [
      "How does the wolf try to knock down the houses?",
      "He blows",
      "He paints",
      "He sings"
    ],
    0
  ],
  [
    [
      "Какой домик самый крепкий?",
      "Бумажный",
      "Соломенный",
      "Кирпичный"
    ],
    [
      "Qaysi uy eng mustahkam?",
      "Qoğozdan",
      "Somondan",
      "Ğiştdan"
    ],
    [
      "Which house is strongest?",
      "Paper",
      "Straw",
      "Brick"
    ],
    2
  ],
  [
    [
      "Куда бегут поросята за помощью?",
      "К морю",
      "В крепкий дом",
      "В облака"
    ],
    [
      "Çöçqalar yordam uçun qayerga boradi?",
      "Dengizga",
      "Mustahkam uyga",
      "Bulutlarga"
    ],
    [
      "Where do the pigs go for safety?",
      "To the sea",
      "To the strong house",
      "To the clouds"
    ],
    1
  ],
  [
    [
      "Что помогает поросятам спастись?",
      "Прочный дом",
      "Волшебная палочка",
      "Лодка"
    ],
    [
      "Çöçqalarga nima yordam beradi?",
      "Mustahkam uy",
      "Sehrli tayoqça",
      "Qayiq"
    ],
    [
      "What helps the pigs stay safe?",
      "A strong house",
      "A magic wand",
      "A boat"
    ],
    0
  ],
  [
    [
      "Что лучше делать братьям в трудную минуту?",
      "Ссориться",
      "Прятать помощь",
      "Помогать друг другу"
    ],
    [
      "Qiyin paytda aka-ukalar nima qilişi kerak?",
      "Janjallaşiş",
      "Yordamni yaşiriş",
      "Bir-biriga yordam beriş"
    ],
    [
      "What should the brothers do in a difficult moment?",
      "Argue",
      "Hide help",
      "Help each other"
    ],
    2
  ],
  [
    [
      "Чему учит эта сказка?",
      "Спешить всегда",
      "Стараться и дружить",
      "Бросать работу"
    ],
    [
      "Bu ertak nimani örgatadi?",
      "Doim şoşilişni",
      "Tirişqoqlik va döstlikni",
      "İşni taşlaşni"
    ],
    [
      "What does the tale teach?",
      "Always rush",
      "Work carefully and be kind",
      "Give up"
    ],
    1
  ]
]
LANG_INDEX = {"ru": 0, "uz": 1, "en": 2}

def public_questions(language):
    index = LANG_INDEX[language]
    return [{"id": i + 1, "text": row[index][0], "options": row[index][1:]}
            for i, row in enumerate(QUESTIONS)]

def score_answers(answers):
    if len(answers) != len(QUESTIONS) or any(type(a) is not int or not 0 <= a <= 2 for a in answers):
        raise ValueError("Invalid answers")
    return sum(a == q[3] for a, q in zip(answers, QUESTIONS))
