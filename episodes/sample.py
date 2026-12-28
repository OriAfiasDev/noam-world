EP = dict(
 id='sample', format='long', start_level=0, seed=5, mood='happy',
 title='דוגמת קולות', description='', tags=[],
 scenes=[
  dict(bg='rack', sky=0.35, chars={'noam': dict(x=0.5)}, beats=[
    dict(say=['noam', 'שלום, אני נועם. הגעתם לעולם שלי.'], cam='close'),
    dict(say=['noam', 'אצלנו, מי שממצמץ מקבל שקל. ואני? אני כמעט לא ממצמץ.'], cam='close'),
  ]),
  dict(bg='home', sky=0.45, chars={'noam': dict(x=0.25), 'yoav': dict(x=0.5), 'maayan': dict(x=0.75)}, beats=[
    dict(say=['yoav', 'נועם, יש לי רעיון. בוא נעשה תחרות!']),
    dict(say=['maayan', 'למה? למה תמיד צריך תחרות?']),
    dict(say=['noam', 'כי ככה זה אצלנו, מעיין.'], to='maayan'),
  ]),
  dict(bg='home', sky=0.45, chars={'noam': dict(x=0.35), 'roi': dict(x=0.68)}, beats=[
    dict(say=['roi', 'נועם. אתה שוב מדבר עם המצלמה?'], to='noam'),
    dict(say=['noam', 'אולי.'], expr={'noam': 'meh'}),
  ]),
 ])
