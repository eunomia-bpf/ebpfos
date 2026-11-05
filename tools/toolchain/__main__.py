if __package__:
    from . import main
else:
    from __init__ import main

raise SystemExit(main())
