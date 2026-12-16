frappe.query_reports["Jahresurlaubsübersicht"] = {
    restore_hr_sidebar: function () {
        const route = frappe.get_route();
        const sidebar = frappe.app && frappe.app.sidebar;

        if (
            sidebar &&
            !sidebar.sidebar_title &&
            route[0] === "query-report" &&
            route[1] === "Jahresurlaubsübersicht"
        ) {
            sidebar.setup("HR Addon");
        }
    },

    onload: function () {
        this.restore_hr_sidebar();
    },

    after_refresh: function () {
        this.restore_hr_sidebar();
    },

    filters: [
        {
            fieldname: "year",
            label: __("Jahr"),
            fieldtype: "Int",
            reqd: 1,
            default: new Date().getFullYear(),
        },
        {
            fieldname: "employee",
            label: __("Mitarbeiter"),
            fieldtype: "MultiSelectList",
            get_data: function (txt) {
                return frappe.db.get_link_options(
                    "Employee", txt
                );
            },
            description: __(
                "Leer = alle aktiven Mitarbeiter; Auswahl blendet gezielt ein/aus."
            ),
        },
    ],

    formatter: function (
        value, row, column, data, default_formatter
    ) {
        return default_formatter(
            value, row, column, data
        );
    },
};
