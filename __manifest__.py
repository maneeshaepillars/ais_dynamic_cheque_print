# -*- coding: utf-8 -*-
{
    'name': 'Dynamic Bank Cheque Management',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Payment',
    'summary': 'Advanced Cheque Management with Dynamic Printing & Multi-Bank Support',

    'description': """
Dynamic Bank Cheque Management Module for Odoo 19
================================================

Features:
---------
* Multi-bank and multi-chequebook management
* Dynamic cheque printing with customizable templates
* Cheque attribute configuration (position, font, size)
* Automatic amount to words conversion (multi-currency)
* Cheque lifecycle tracking (Draft -> Issued -> Cleared/Bounced/Cancelled)
* Integration with Vendor Bills and Customer Payments
* Cheque history and audit trail
* Post-dated cheque management
* Cheque book leaf management with serial numbers
* Bounced cheque handling with re-issue workflow
* PDF cheque preview before printing
* Batch cheque printing
* Dashboard with analytics
* Security with role-based access
""",


















    'author': 'Custom Development',
    'website': 'https://github.com/custom-dev',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'account',
        'mail',
    ],

    'external_dependencies': {
        'python': ['num2words'],
    },

    'data': [
        # -------------------
        # Security
        # -------------------
        'security/cheque_security.xml',
        'security/ir.model.access.csv',

        # -------------------
        # Data
        # -------------------
        'data/cheque_sequence.xml',
        'data/cheque_status_data.xml',
        'data/cheque_template_demo_data.xml',

        # -------------------
        # Core Views (Independent)
        # -------------------
        'views/cheque_book_views.xml',
        'views/cheque_leaf_views.xml',
        'views/cheque_template_views.xml',

        # -------------------
        # Dependent Views
        # -------------------
        'views/res_bank_views.xml',

        # -------------------
        # Other Views
        # -------------------
        'views/cheque_transaction_views.xml',
        'views/account_payment_views.xml',
        'views/account_move_views.xml',
        'views/cheque_dashboard_views.xml',
        'views/menu_views.xml',

        # -------------------
        # Reports
        # -------------------
        'reports/cheque_print_report.xml',
        'reports/cheque_print_template.xml',

        # -------------------
        # Wizards
        # -------------------
        'wizards/cheque_issue_wizard_views.xml',
        'wizards/cheque_bounce_wizard_views.xml',
        'wizards/batch_cheque_print_wizard_views.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'ais_dynamic_cheque_print/static/src/css/cheque_dashboard.css',
            'ais_dynamic_cheque_print/static/src/xml/cheque_dashboard.xml',
            'ais_dynamic_cheque_print/static/src/js/cheque_dashboard.js',
        ],
    },

    'installable': True,
    'application': True,
    'auto_install': False,
}
