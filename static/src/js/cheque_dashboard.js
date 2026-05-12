/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class ChequeDashboard extends Component {
    static template = "ais_dynamic_cheque_print.ChequeDashboard";
    // Accept any props forwarded by the action manager
    static props = ["*"];

    setup() {
        this.orm    = useService("orm");
        this.action = useService("action");

        this.state = useState({
            stats: {
                totalTransactions: 0,
                outgoingTotal:     0,
                incomingTotal:     0,
                pendingClearance:  0,
                bouncedCount:      0,
                postdatedCount:    0,
                availableLeaves:   0,
                thisMonthAmount:   0,
            },
            recentTransactions: [],
            loading: true,
            error:   false,
        });

        onWillStart(async () => {
            await this._loadData();
        });
    }

    async _loadData() {
        try {
            const transactions = await this.orm.searchRead(
                "cheque.transaction",
                [],
                ["id", "transaction_type", "amount", "state", "is_postdated", "cheque_date"],
                { limit: 0 }   // 0 = no limit
            );

            const today          = new Date();
            const firstOfMonth   = new Date(today.getFullYear(), today.getMonth(), 1);

            let outgoingTotal    = 0;
            let incomingTotal    = 0;
            let pendingClearance = 0;
            let bouncedCount     = 0;
            let postdatedCount   = 0;
            let thisMonthAmount  = 0;

            for (const t of transactions) {
                const amt = t.amount || 0;
                if (t.transaction_type === "outgoing") {
                    outgoingTotal += amt;
                } else {
                    incomingTotal += amt;
                }

                if (["issued", "deposited"].includes(t.state)) {
                    pendingClearance++;
                }
                if (t.state === "bounced") {
                    bouncedCount++;
                }
                if (t.is_postdated && ["confirmed", "issued"].includes(t.state)) {
                    postdatedCount++;
                }

                if (t.cheque_date) {
                    // cheque_date arrives as "YYYY-MM-DD" string from the ORM
                    const d = new Date(t.cheque_date);
                    if (d >= firstOfMonth) {
                        thisMonthAmount += amt;
                    }
                }
            }

            const availableLeaves = await this.orm.searchCount(
                "cheque.leaf",
                [["state", "=", "available"]]
            );

            const recentTransactions = await this.orm.searchRead(
                "cheque.transaction",
                [],
                ["name", "cheque_number", "partner_id", "amount", "cheque_date", "state"],
                { limit: 10, order: "create_date desc" }
            );

            this.state.stats = {
                totalTransactions: transactions.length,
                outgoingTotal,
                incomingTotal,
                pendingClearance,
                bouncedCount,
                postdatedCount,
                availableLeaves,
                thisMonthAmount,
            };
            this.state.recentTransactions = recentTransactions;
            this.state.loading            = false;
        } catch (err) {
            console.error("[v0] ChequeDashboard error:", err);
            this.state.loading = false;
            this.state.error   = true;
        }
    }

    formatCurrency(amount) {
        return new Intl.NumberFormat("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        }).format(amount || 0);
    }

    _openTransactions(domain) {
        this.action.doAction({
            type:      "ir.actions.act_window",
            name:      "Cheque Transactions",
            res_model: "cheque.transaction",
            view_mode: "list,form",
            views:     [[false, "list"], [false, "form"]],
            domain:    domain || [],
        });
    }

    openOutgoingCheques()  { this._openTransactions([["transaction_type", "=", "outgoing"]]); }
    openIncomingCheques()  { this._openTransactions([["transaction_type", "=", "incoming"]]); }
    openPendingCheques()   { this._openTransactions([["state", "in", ["issued", "deposited"]]]); }
    openBouncedCheques()   { this._openTransactions([["state", "=", "bounced"]]); }
    openPostdatedCheques() {
        this._openTransactions([
            ["is_postdated", "=", true],
            ["state", "in", ["confirmed", "issued"]],
        ]);
    }

    openChequeBooks() {
        this.action.doAction({
            type:      "ir.actions.act_window",
            name:      "Cheque Books",
            res_model: "cheque.book",
            view_mode: "list,form",
            views:     [[false, "list"], [false, "form"]],
        });
    }
}

registry.category("actions").add("cheque_dashboard", ChequeDashboard);
