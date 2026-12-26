# PinPointNet dashboard

One static page. The three trained models (efficiency, power, head) run in the browser; there is no server.

Deploy on Vercel: New Project → upload this folder (or run `vercel deploy` inside it). No build step and no settings needed.

The page holds the model weights only: no catalogue curves and no real pump data. Pick Efficiency, Power or Head to predict; any measured points you enter are taken as exact and the curve passes through them.
