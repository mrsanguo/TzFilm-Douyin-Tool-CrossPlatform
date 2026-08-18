tell application "System Events" to tell process "Google Chrome"
	set mi to menu item "允许 Apple 事件中的 JavaScript" of menu "开发者" of menu item "开发者" of menu "显示" of menu bar 1
	try
		set mark to value of attribute "AXMenuItemMarkChar" of mi
	on error
		set mark to "no-mark-attr"
	end try
	return "mark=" & mark
end tell
