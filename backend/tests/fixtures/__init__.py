# Synthetic test fixtures — realistic but entirely fake financial data.
# No real account numbers, names, or transactions anywhere in this file.

CHASE_CC_CSV = """Transaction Date,Post Date,Description,Category,Type,Amount,Memo
01/15/2026,01/16/2026,FAKEWAY GROCERY 001,Groceries,Sale,-82.50,
01/16/2026,01/17/2026,TESTCO WAREHOUSE 99,Shopping,Sale,-145.00,
01/17/2026,01/18/2026,MOCK BURGER JOINT,Food & Drink,Sale,-23.75,
01/18/2026,01/19/2026,SYNTH GAS STATION,Gas,Sale,-55.00,
01/20/2026,01/21/2026,FAKE AIR TRAVEL,Travel,Sale,-320.00,
01/21/2026,01/22/2026,AMAZON MKTPL*XXXXTEST,Shopping,Sale,-39.99,
01/22/2026,01/23/2026,Amazon.com*YYYYTEST,Shopping,Sale,-19.99,
01/23/2026,01/24/2026,RETURNED ITEM STORE,Shopping,Return,25.00,
01/24/2026,01/25/2026,CASHBACK OFFER,Fees & Adjustments,Adjustment,5.00,
01/25/2026,01/26/2026,Payment Thank You - Web,,Payment,500.00,
"""

BOFA_CC_CSV = """Posted Date,Reference Number,Payee,Address,Amount
01/10/2026,24445006003300480100001,"FAKE DINER 800-555-0001 VA","800-555-0001  VA ",-45.20
01/11/2026,24445006003300480100002,"SYNTH PHARMACY 888-555-0002 MD","888-555-0002  MD ",-12.99
01/12/2026,24445006003300480100003,"MOCK STREAMING CO 800-555-0003 CA","800-555-0003  CA ",-15.99
01/13/2026,24445006003300480100004,"Online payment from CHK 0000","",350.00
"""

BANK_CHECK_CSV = """Description,,Summary Amt.
Beginning balance as of 01/01/2026,,"10,000.00"
Total credits,,"2,000.00"
Total debits,,"-5,000.00"
Ending balance as of 01/31/2026,,"7,000.00"

Date,Description,Amount,Running Bal.
01/01/2026,Beginning balance as of 01/01/2026,,"10,000.00"
01/05/2026,"FAKE ELECTRIC CO DES:BILLPAY ID:XXXXX","-120.00","9,880.00"
01/10/2026,"MOCK INTERNET SVC DES:AUTOPAY ID:XXXXX","-80.00","9,800.00"
01/15/2026,"Online Banking transfer to SAV 0000 Confirmation# XXXXX00001","-500.00","9,300.00"
01/20/2026,"CHASE CREDIT CRD DES:EPAY ID:XXXXX00002 INDN:TEST CO ID:XXXXX00001 WEB","-350.00","8,950.00"
01/25/2026,"Online Banking transfer from SAV 0000 Confirmation# XXXXX00003","1,000.00","9,950.00"
01/28/2026,Check 001,"-150.00","9,800.00"
"""

BANK_SAVINGS_CSV = """Description,,Summary Amt.
Beginning balance as of 01/01/2026,,"5,000.00"
Total credits,,"500.00"
Total debits,,"-1,000.00"
Ending balance as of 01/31/2026,,"4,500.00"

Date,Description,Amount,Running Bal.
01/01/2026,Beginning balance as of 01/01/2026,,"5,000.00"
01/05/2026,"Online Banking transfer from CHK 0000 Confirmation# XXXXX00010","500.00","5,500.00"
01/15/2026,"Online Banking transfer to CHK 0000 Confirmation# XXXXX00011","-1,000.00","4,500.00"
01/31/2026,"Interest Earned","0.42","4,500.42"
"""
