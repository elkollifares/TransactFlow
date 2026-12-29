"""Aperçu hors ligne : python3 transactflow_dataverse.py
Avec --publish, lit le bilan de l'API locale et met à jour la description
d'un compte de démonstration Dynamics 365 via Dataverse. Utiliser uniquement
un compte de test dédié : sa description sera remplacée. Définir DATAVERSE_URL
(https://organisation.crm.dynamics.com), DEMO_ACCOUNT_ID (GUID) et
DATAVERSE_TOKEN (jeton OAuth temporaire pour cet environnement). Vérifier
ensuite les totaux dans la fiche du compte. Aucun détail individuel transmis.
"""
from uuid import UUID
from decimal import Decimal
import json
import os
import sys
import urllib.request as http
from urllib.parse import urlsplit


def publish(url, payload, method='POST'):
    if sys.argv[1:] == []:
        print(method, url, json.dumps(payload, indent=2))
        return
    if sys.argv[1:] != ['--publish']:
        sys.exit('Run without flags for preview or use --publish')
    if urlsplit(url).scheme != 'https' or not allowed(urlsplit(url).hostname or ''):
        sys.exit('Check the target environment URL')
    request = http.Request(url, data=json.dumps(payload).encode(), method=method,
                           headers={'Authorization': authorization(), 'Content-Type': 'application/json'})
    # Never forward credentials through redirects.
    request.add_header('If-Match', '*')
    opener = http.build_opener(NoRedirect())
    with opener.open(request, timeout=20) as response:
        print(method, response.status, url)


class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def allowed(host):
    return host.endswith('.dynamics.com')


def authorization():
    return 'Bearer ' + os.environ['DATAVERSE_TOKEN']


if __name__ == '__main__':
    base = os.getenv('DATAVERSE_URL', 'https://example.crm.dynamics.com').rstrip('/')
    account = UUID(os.getenv('DEMO_ACCOUNT_ID', '00000000-0000-0000-0000-000000000000'))
    totals = {'totalIncome': 100, 'totalExpense': 35, 'balance': 65}
    if sys.argv[1:] == ['--publish']:
        if not account.int or not os.getenv('DATAVERSE_URL'):
            sys.exit('Configurer un compte de démonstration et son environnement')
        with http.urlopen('http://localhost:5090/api/transactions/summary', timeout=10) as source:
            totals = json.load(source, parse_float=Decimal)
    income, expenses, balance = [Decimal(str(totals[k])) for k in ('totalIncome', 'totalExpense', 'balance')]
    if not all(v.is_finite() for v in (income, expenses, balance)) or income - expenses != balance:
        sys.exit('Bilan incohérent')
    publish(f'{base}/api/data/v9.2/accounts({account})', {
        'description': f'TransactFlow | Revenus {income} | Dépenses {expenses} | Solde {balance}'}, 'PATCH')
