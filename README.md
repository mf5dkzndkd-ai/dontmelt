# Don't Melt! video robot

Makes 10 Shorts a day about Don't Melt!, posts them to YouTube and TikTok by itself, and makes more of whatever people like.
Your username and "16+ only for now" are in every video.

It runs on Railway. Railway's free plan gives you $5 of use every month and needs no card. This uses about $2 of it.

## Set it up (once, on a computer)

1. **GitHub.** Make a free account on github.com. Press **+**, then **New repository**. Call it `video-robot`, pick **Private**, press **Create repository**. Press **uploading an existing file**. Unzip this download, open the folder, select everything inside it and drag it onto the page. Press **Commit changes**.
2. **Railway.** Go to railway.com and log in with GitHub. Press **New Project**, pick **GitHub repo**, click `video-robot`, then **Deploy Now**. If it isn't in the list, let Railway see your repositories first (it asks). Building takes a few minutes.
3. **Memory.** Right-click the empty space around the box, press **Volume**, pick `video-robot`, and type `/data` as the mount path. Press **Deploy** if that button shows up. Without this the robot forgets everything when it restarts, and its page tells you so.
4. **Address.** Click the box, then **Settings**, **Networking**, **Generate Domain**. If it asks for a port, type `8080`.
5. **Password.** Open the address right away and choose a password. The first person to open it gets to choose.
6. **Connect.** Press **Make a test video** to see if it works. Then connect TikTok and YouTube. The page shows every step.

It starts making videos as soon as one of them is connected.

## After 30 days

Railway's trial ends and the robot stops. Go to railway.com/workspace/plans, switch to the **Free** plan, then open the box and press **Redeploy**. Do it within 30 days, or Railway deletes the robot's memory.

## Good to know

- Videos go out between 8:00 AM and 9:30 PM Central, an hour and a half apart. They are handed over up to 23 hours early, so you can still delete one in YouTube Studio or Buffer.
- It learns from your own videos, not from other people's. YouTube's numbers show up after some hours, TikTok's after about a day.
- YouTube and TikTok can hold back accounts that post a lot of similar videos. If your views drop hard, lower **Videos a day** on the page.
- TikTok shows a "promotional content" label. That's their rule when you promote your own game.
- Never share the address together with your password. Whoever has both can post on your accounts.

## For whoever changes the code

`app.py` is the page, `robot.py` posts and remembers, `brain.py` decides what to make, `machine/` draws the videos and makes the sound.
`python test.py` checks everything against a pretend internet, `python test.py videos` draws every idea too.
After changing `machine/blocks.c`, run `machine/build.sh`.
