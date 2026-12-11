// RieckMedia HR Addon – Personalakte
// Manuelle Dokumente für die Personalakte anlegen und den
// DATEV-Spiegel vorbereiten.

frappe.pages["personalakte"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Personalakte"),
		single_column: true,
	});

	const root = $(page.body);
	const esc = (value) =>
		frappe.utils.escape_html(String(value ?? ""));

	const categoryOptions = [
		"Arbeitsvertrag",
		"Nachtrag",
		"Vereinbarung",
		"Zeitnachweis",
		"Lohnabrechnung",
		"Jahresunterlagen",
		"Sonstiges",
	].join("\n");

	const categoryMap = {
		Arbeitsvertrag: "Contract",
		Nachtrag: "Amendment",
		Vereinbarung: "Agreement",
		Zeitnachweis: "Time Report",
		Lohnabrechnung: "Payroll",
		Jahresunterlagen: "Annual Statement",
		Sonstiges: "Other",
	};

	page.set_primary_action(
		__("Neues Dokument"),
		open_upload_dialog
	);

	root.html(`
		<div class="text-muted" style="margin-bottom: 18px;">
			${__(
				"Dokumente für die Personalakte anlegen. " +
					"Mitarbeiter sehen nur Dokumente mit " +
					"„Für Mitarbeiter sichtbar“; die " +
					"DATEV-Spiegelung wird pro Dokument " +
					"gesteuert."
			)}
		</div>
		<div class="rm-personalakte-list"></div>
	`);

	const list_container = root.find(
		".rm-personalakte-list"
	);

	function open_upload_dialog() {
		const dialog = new frappe.ui.Dialog({
			title: __("Personalakte – neues Dokument"),
			size: "large",
			fields: [
				{
					fieldtype: "Section Break",
					label: __("Dokument"),
				},
				{
					fieldname: "employee",
					fieldtype: "Link",
					options: "Employee",
					label: __("Mitarbeiter"),
					reqd: 1,
					get_query: () => ({
						filters: {
							status: "Active",
						},
					}),
				},
				{
					fieldname: "personalakte_category",
					fieldtype: "Select",
					label: __("Kategorie"),
					options: categoryOptions,
					default: "Arbeitsvertrag",
					reqd: 1,
				},
				{
					fieldname: "document_title",
					fieldtype: "Data",
					label: __("Titel"),
					reqd: 1,
					placeholder: __(
						"z. B. Arbeitsvertrag 2026"
					),
				},
				{
					fieldname: "document_date",
					fieldtype: "Date",
					label: __("Dokumentdatum"),
					default: frappe.datetime.get_today(),
					reqd: 1,
				},
				{
					fieldtype: "Column Break",
				},
				{
					fieldname: "document_file",
					fieldtype: "Attach",
					label: __("Datei"),
					reqd: 1,
				},
				{
					fieldname: "description",
					fieldtype: "Small Text",
					label: __("Beschreibung"),
				},
				{
					fieldtype: "Section Break",
					label: __("Zeitraum (optional)"),
				},
				{
					fieldname: "period_from",
					fieldtype: "Date",
					label: __("Von"),
				},
				{
					fieldname: "period_to",
					fieldtype: "Date",
					label: __("Bis"),
				},
				{
					fieldtype: "Section Break",
					label: __("Sichtbarkeit und Spiegelung"),
				},
				{
					fieldname: "employee_visible",
					fieldtype: "Check",
					label: __("Für Mitarbeiter sichtbar"),
					default: 1,
				},
				{
					fieldname: "mirror_to_datev",
					fieldtype: "Check",
					label: __(
						"In DATEV-Personalakte spiegeln"
					),
					default: 1,
				},
			],
			primary_action_label: __("Dokument anlegen"),
			primary_action(values) {
				if (
					!!values.period_from !==
					!!values.period_to
				) {
					frappe.msgprint(
						__(
							"Bitte entweder beide " +
								"Zeitraum-Felder oder " +
								"keines ausfüllen."
						)
					);
					return;
				}

				values.personalakte_category =
					categoryMap[
						values.personalakte_category
					] || "Other";

				frappe.call({
					method:
						"hr_addon.hr_addon.doctype." +
						"employee_document." +
						"employee_document." +
						"create_personalakte_document",
					args: values,
					freeze: true,
					freeze_message: __(
						"Dokument wird angelegt..."
					),
				}).then((response) => {
					if (!response.message) {
						return;
					}

					dialog.hide();

					frappe.show_alert({
						message: __(
							"Dokument {0} wurde angelegt.",
							[response.message.name]
						),
						indicator: "green",
					});

					load_recent();
				});
			},
		});

		dialog.show();
	}

	function load_recent() {
		frappe.db
			.get_list("Employee Document", {
				fields: [
					"name",
					"employee",
					"employee_name",
					"document_title",
					"personalakte_category",
					"document_type",
					"read_status",
					"folder",
					"creation",
				],
				limit: 25,
				order_by: "creation desc",
			})
			.then((rows) => {
				if (!rows || !rows.length) {
					list_container.html(
						`<div class="text-muted">${__(
							"Noch keine Dokumente vorhanden."
						)}</div>`
					);
					return;
				}

				const body = rows
					.map((row) => {
						const name = encodeURIComponent(
							row.name
						);

						return `
							<tr>
								<td>${esc(
									row.employee_name ||
										row.employee
								)}</td>
								<td>
									<a href="/app/employee-document/${name}">
										${esc(
											row.document_title
										)}
									</a>
								</td>
								<td>${esc(
									row.personalakte_category ||
										"–"
								)}</td>
								<td>${esc(
									row.document_type || "–"
								)}</td>
								<td>${esc(
									row.read_status || "–"
								)} / ${esc(
									row.folder || "–"
								)}</td>
								<td>${esc(
									frappe.datetime.str_to_user(
										row.creation
									)
								)}</td>
							</tr>
						`;
					})
					.join("");

				list_container.html(`
					<table class="table table-sm table-hover">
						<thead>
							<tr>
								<th>${__("Mitarbeiter")}</th>
								<th>${__("Dokument")}</th>
								<th>${__("Kategorie")}</th>
								<th>${__("Typ")}</th>
								<th>${__("Status")}</th>
								<th>${__("Erstellt")}</th>
							</tr>
						</thead>
						<tbody>${body}</tbody>
					</table>
				`);
			});
	}

	load_recent();
};
