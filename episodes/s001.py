EP = dict(
 id='s001', format='short', start_level=2, seed=31, mood='happy',
 title='המילה שאסור להגיד 🤫 | העולם של נועם #shorts',
 description='בעולם של נועם יש מילה אחת שאסור להגיד. יואב אמר אותה. אופס.\nהעולם של נועם: סדרה מצוירת ומצחיקה לילדים בעברית.',
 tags=['העולם של נועם', 'סרטונים מצחיקים לילדים', 'סדרה מצוירת בעברית', 'אנימציה לילדים', 'shorts'],
 scenes=[
  dict(bg='rack', sky=0.45, chars={'noam': dict(x=0.5)}, beats=[
    dict(say=['noam', 'אני נועם, ובעולם שלי יש מילה אחת שאסור להגיד.', "an'i no'am, uva'ol'am Sel'i jeS mil'a ax'at Se'as'ur lehag'id."], cam='close'),
    dict(say=['noam', 'המילה היא... לא, אני לא אגיד אותה.', "hamil'a h'i... lo, an'i lo ag'id ot'a."], cam='close', expr={'noam': 'meh'}),
  ]),
  dict(bg='home', sky=0.45, chars={'noam': dict(x=0.3), 'yoav': dict(x=0.72)}, beats=[
    dict(say=['yoav', 'וואו, החדר שלך ממש... נקי!', "v'au, hax'eder Selx'a mam'aS... nak'i!"]),
    dict(sfx='gasp', dur=0.9, expr={'noam': 'shock', 'yoav': 'shock'}),
    dict(say=['noam', 'יואב! אמרת את המילה!', "jo'av! am'arta et hamil'a!"], to='yoav'),
    dict(say=['yoav', 'אוי לא. עכשיו אני צריך לשבת דקה בלי לזוז.', "oj lo. axS'av an'i tsar'ix laS'evet dak'a bl'i laz'uz."], expr={'yoav': 'sad'}),
    dict(say=['noam', 'החוק אומר: מי שאומר את המילה, קופא לדקה שלמה.', "hax'ok om'er: mi Se'om'er et hamil'a, kof'e ledak'a Slem'a."], cam='close', expr={'noam': 'happy'}),
    dict(enter='maayan', x=0.52, e='happy'),
    dict(say=['maayan', 'יואב קפוא? מעולה! זה הזמן לספר לו בדיחה.', "jo'av kaf'u? me'ul'e! ze haz'man lesap'er l'o bdix'a."]),
    dict(say=['maayan', 'למה הכפית עצובה? כי כל היום מערבבים אותה.', "l'ama hakap'it atsuv'a? ki kol haj'om me'arbev'im ot'a."], to='yoav'),
    dict(say=['yoav', 'אסור לי... לצחוק...', "as'ur l'i... litsx'ok..."], expr={'yoav': 'happy'}, cam='yoav'),
    dict(say=['noam', 'אם הוא יצחק הוא ירחף. ואם הוא ירחף, הוא זז.', "im h'u jitsx'ak h'u jerax'ef. ve'im h'u jerax'ef, h'u z'az."], cam='close'),
    dict(say=['yoav', 'חה חה! אוי לא!', "xa x'a! oj l'o!"]),
    dict(float='yoav', up=0.2),
    dict(say=['maayan', 'זזת! עכשיו עוד דקה!', "z'azta! axS'av 'od dak'a!"], to='yoav'),
    dict(say=['noam', 'וככה יואב בילה אצלנו את כל אחר הצהריים. על התקרה.', "vex'axa jo'av bil'a ets'lenu et kol axar hatsohor'ajim. al hatikr'a."], cam='close'),
    dict(say=['noam', 'אל תגידו את המילה. ואל תלחצו על הכפתור.', "al tag'idu et hamil'a. ve'al tilxats'u al hakaft'or."], cam='close'),
  ]),
 ])
