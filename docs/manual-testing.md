# Manual testing checklist (and a tour of every page)

Do this before the demo. To start from fresh demo data, delete the `data` folder (or run `python main.py init-db --reset --seed`), then double-click **start.bat** (or run `python run_web.py`) and open http://127.0.0.1:5000. Tick each box. Screenshots are in `docs/screenshots/`.

In this checklist, **"manager"** means the first account you create, and **"staff"** means a second account you create and approve as Finance staff.

---

## 🔑 Accounts and login (`13-first-start.png`, `14-waiting-for-approval.png`, `15-users-page.png`)

What it is: nobody can see or change anything without logging in, and everyone has their own password.

- [ ] First start → "Welcome! Create the manager account". Fill in your name, username and your own password (twice) → you are logged in as **Manager**.
- [ ] Log out → login page. Click **Create an account**, make a second account (e.g. `staff1`) with a different password.
- [ ] Try to log in with it → "Your account is not active. A manager must approve it first."
- [ ] Log in as the manager → **Users** → the new account is under "Waiting for approval" → click **Finance staff**.
- [ ] Log out, log in as the new account → it works; there is **no Users** menu item for staff.
- [ ] Wrong password → "Wrong username or password."
- [ ] **My account** → change your password (current password needed) → log out → log in with the new one.
- [ ] Manager → Users → try to make yourself Finance staff → refused ("last manager").
- [ ] Manager → Users → **Reset password** for the staff account → a temporary password is shown once.

## 📊 Dashboard (`02-dashboard.png`)

What it is: the to-do list of the finance team.

- [ ] Four cards: **On hold, Needs approval, Ready to pay, Paid**, each with a count and a total in TL.
- [ ] Click **On hold** → the invoice list opens with only On-hold invoices (`03-invoices-onhold.png`). The number of rows = the number on the card.
- [ ] Do the same for the other three cards.
- [ ] The **Work queue** lists invoices that still need something. Click a row → the invoice opens.

## 🧾 One invoice: the PAY case (`04-invoice-pay.png`)

What it is: the three documents side by side and the decision.

- [ ] Open **INV-3301** (Not checked). Press **Run 3-way check** → green **PAY**, 6 rule lines, status **Ready to pay**.
- [ ] The table shows *Ordered 100 · Received 100 · Billed before 0 · Billed now 100 · +2.00%*.
- [ ] **Correct a billed price:** price `53.50`, reason `Supplier sent a new bill` → it is checked again **by itself** → red **HOLD**, "7.00% above… 350.00 TL extra", an alert with a next step.
- [ ] Press **Run 3-way check** again → still HOLD, the alert says it was already open (no second message).
- [ ] Try to save a price without a reason → the browser/server refuses.

## 🟡 Needs approval as staff, then as manager (`05-needs-approval-staff.png`, `11-manager-approve.png`)

What it is: some problems only need a manager's OK; staff can't give it.

- [ ] As **staff**, open **INV-3298** → ASK MANAGER (price +3.4% and above 100,000 TL). There is **no** Approve button, only the note "A manager must log in…".
- [ ] Log out, log in as **manager**, open INV-3298 → **Manager decision** box with a Reason field.
- [ ] Approve with an empty reason → refused. Approve with `Price rise agreed by phone` → **PAY, approved by Ayşe Demir**, status Ready to pay.
- [ ] Press **Run 3-way check** again → still Ready to pay (the approval is kept).
- [ ] **Mark as paid** (reference `EFT-0042`) → status Paid; "Approvals & payment" shows the payment. The Pay button is gone.

## ⛔ HOLD can't be approved away

- [ ] As manager, open **INV-3285** (40 chairs billed, 30 received) → HOLD. There is a **Reject** button but no **Approve** button.
- [ ] Reject with a reason → status Rejected, red banner. Run check is gone.
- [ ] **Reopen** with a reason → status Not checked → Run check → HOLD again.
- [ ] Open **INV-3295** → red banner "Security hold … 8 day(s) left" (bank account changed 6 days ago).

## 📦 Orders & receipts (`06-receipt-autocomplete.png`, `07-receipt-overdelivery.png`)

What it is: document 1 (what we ordered) and document 2 (what arrived).

- [ ] In **Record goods that arrived**, choose **PO-118**. The item field is empty; quantity is empty (nothing pre-filled).
- [ ] Type `bo` in the item field → a list shows BOX-A. Use **↓** and **Enter** to pick it.
- [ ] Type quantity `150` → the table shows *After saving: 250 (+150 extra)* in red and a warning.
- [ ] Save → message about the over-delivery; any open invoice of PO-118 is re-checked.
- [ ] Try item `XYZ` → "is not on this purchase order".
- [ ] As manager, **Amend an order** shows (staff don't see it).

## ➕ New invoice (`08-new-invoice-duplicate.png`)

- [ ] Choose **PO-118** → right side shows what can still be billed and the invoices already entered (INV-3301, AP-3301).
- [ ] Type supplier invoice number `ap 3301` → red "This number is already used" **before saving**. Save stays disabled until you give a reason.
- [ ] Type a new number, item BOX-A, quantity 100, price 50 → saved → open it and run check → **HOLD** (the 100 boxes are already billed on INV-3301).

## 🏢 Suppliers (`09-suppliers.png`)

- [ ] There is no Code field. Add "Test Trading" → it gets the next code (S-6).
- [ ] Type "Anadolu Packing" → warning "similar company name" with S-1.
- [ ] Type "Anadolu Packaging Ltd" → "can't be added twice", button disabled.
- [ ] Type an IBAN that S-2 uses → warning; as staff: "Only a manager can allow that".
- [ ] Wrong IBAN like `TR110006400000999888777666` → "has a wrong check number (typo?)".
- [ ] **Change bank account** of S-4 with a reason → message "… re-checked and held for 14 days"; the table shows **Hold · 14 day(s) left**. INV-3297 is now On hold.

## 🔔 Alerts (`10-alerts.png`)

- [ ] **Open** tab: each alert has title, invoice/PO/supplier, severity, money at risk, next step, and the channel status.
- [ ] Without `.env`, channels show **Not configured**. Never "Sent".
- [ ] Under such an alert, **Show the message that would have been sent** opens the exact message text.
- [ ] **Resolved** tab: alerts whose problem is fixed, with the reason.

## ⚙️ Settings → Notifications

What it is: a manager turns on Telegram and email in the browser, without editing `.env` and without a restart. You need your own Telegram bot (from @BotFather) and a Gmail App Password. To try it as a fresh install, rename `.env` first (and rename it back afterwards).

- [ ] As **staff**: there is **no Settings** menu item, and typing `#/settings` shows the Dashboard.
- [ ] As **manager**: **Settings** is in the menu. Both cards say **Not set up**; steps 2 and 3 are greyed out.
- [ ] Paste `123:abc` → "This does not look like a bot token". Paste your real token with one character changed → "Telegram says this bot token is wrong". Nothing is saved.
- [ ] Paste your real token → "Token saved for @yourbot".
- [ ] **Connect** → **Open in Telegram** → press **Start** → within about 2 s: "Connected to …", and the bot sends the ✅ welcome message.
- [ ] **Send test message** → pill **Sent**, the message arrives.
- [ ] **Use another bot** → warning that the chat is disconnected → after saving: "Connect a chat again".
- [ ] Email: **Gmail** → your address, App Password, alert address → **Save** → the password box shows "•••••••• saved".
- [ ] **Send test email** → pill **Sent**, the mail arrives. A wrong App Password → the "use an App Password" hint.
- [ ] Without restarting: check **INV-3301**, set BOX-A to **53.50** with a reason → **HOLD**; on the invoice and on Alerts, **Telegram Sent** and **Email Sent**.
- [ ] Wi-Fi off, reload Settings → the page opens at once and shows "Cannot reach Telegram".

## 🌙 Theme

- [ ] Sun/moon button switches dark ⇄ light (`12-dashboard-light.png`); refresh keeps the choice.

## ⌨️ CLI (same database)

- [ ] `python main.py invoice list` before login → "Please log in first".
- [ ] `python main.py login --username <your username>` → logged in with the same account as in the browser.
- [ ] `python main.py invoice show INV-3301` shows the changes you made in the browser (same database).
- [ ] `python main.py audit` lists who did what, including your browser actions.
