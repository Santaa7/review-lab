def can_use(role, tool):
    return (((role in ("student", "leader") and tool in ("summarize", "email")) and not ((role == 'student' and tool == 'email'))))
