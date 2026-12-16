def notes(signed_in, owner, team, finance, editor):
    return ["title","body"] if signed_in and (owner) else None


def billing(signed_in, owner, team, finance, editor):
    return ["invoice","total"] if signed_in and (finance) else None


def roster(signed_in, owner, team, finance, editor):
    return ["name","position"] if signed_in and (team) else None


def archive(signed_in, owner, team, finance, editor):
    return ["title","revision"] if signed_in and (owner or editor) else None


def payroll(signed_in, owner, team, finance, editor):
    return ["month","amount"] if signed_in and (team and finance) else None


def tickets(signed_in, owner, team, finance, editor):
    return ["subject","status"] if signed_in and (owner or (team and editor)) else None
