tell application "System Events" to tell process "Google Chrome"
	click menu item "允许 Apple 事件中的 JavaScript" of menu "开发者" of menu item "开发者" of menu "显示" of menu bar 1
	delay 1
	set v to value of menu item "允许 Apple 事件中的 JavaScript" of menu "开发者" of menu item "开发者" of menu "显示" of menu bar 1
	return "checked=" & v
end tell
