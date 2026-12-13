"""Show one row per statutory question, never one per scenario."""
from assurance.charts import panel, center, TEAL, MUTED, INK, PAPER
from .run import HERE, measure


def render():
    rows = measure()
    f = panel('CANADIAN STATUTES', 'Can the reader answer the whole question?')
    f.text(40,139,'Five selected provisions compared with published federal guidance.',22,MUTED)
    for x,title in [(442,'Strict'),(635,'Flexible'),(850,'New schedules')]:
        center(f,x,187,title,20,INK,True)
    for i,(key,name) in enumerate([('3','Voter age and citizenship'),('184','Vacation weeks'),
              ('184.01','Vacation pay rate'),('230(1.1)','Notice period'),('235(1)','Severance with just cause')]):
        y = 227+47*i
        f.text(40,y+6,name,20,weight=600)
        for x,reader in [(442,'strict'),(635,'flexible'),(850,'schedule')]:
            state = rows[key][reader]['status']
            label,bg,fg = {'MATCH':('Matched',TEAL,PAPER),'INCOMPLETE':('Partial','#fee1ad',INK),
                           'REFUSED':('Declined','#e1e9eb',MUTED),'MISMATCH':('Wrong','#fdbda9',INK)}[state]
            f.rect(x-89,y-19,178,36,bg,7)
            center(f,x,y+6,label,19,fg,True)
    f.text(40,484,'The new schedule reader was built using these examples. This was an open test.',20,MUTED)
    return f.finish()


if __name__=='__main__':
    (HERE/'results.svg').write_bytes(render())
